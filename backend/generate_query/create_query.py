import os
import re
import json
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import sys
import sys, os, datetime
import sys
from tenacity import RetryCallState

def _log_retry(retry_state: RetryCallState):
    exc = None
    if retry_state.outcome is not None:
        try:
            exc = retry_state.outcome.exception()
        except Exception:
            pass
    sleep = getattr(retry_state, "idle_for", None)
    fn_name = getattr(retry_state.fn, "__name__", "<unknown>")
    print(
        f"[tenacity] {fn_name}: attempt #{retry_state.attempt_number} "
        f"{'(final)' if retry_state.attempt_number == retry_state.retry_object.stop.max_attempt_number else ''} "
        f"{f'– sleeping {sleep:.2f}s' if sleep is not None else ''} "
        f"because {repr(exc)}",
        file=sys.stderr,
        flush=True,
    )




# === Defaults — override via constructor if you prefer env vars ===
API_URL = os.environ["API_URL"]
API_TOKEN = os.environ["API_TOKEN"]

DEFAULT_QUERY_GENERATION_TASK_PATH = "var/query_creation/query-generation-task.md"


def _extract_json_from_content(content: str) -> dict:
    """Extract a JSON object from an LLM response that may contain prose or code fences."""
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        match = re.search(r"(\{.*\})", content, re.DOTALL)
        if not match:
            raise ValueError("No JSON content found in model response.")
        json_str = match.group(1)

    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        # try to unescape common artifacts and parse again
        unescaped = json_str.encode("utf-8").decode("unicode_escape")
        return json.loads(unescaped)


def _normalize_time_filter(obj):
    """If any 'time_filter' fields are stringified JSON, parse them into objects (in place)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "time_filter" and isinstance(v, str):
                try:
                    obj[k] = json.loads(v)
                except json.JSONDecodeError:
                    pass
            else:
                _normalize_time_filter(v)
    elif isinstance(obj, list):
        for item in obj:
            _normalize_time_filter(item)


class QueryGenerator:
    """
    Generates the structured query using:
      1) a generation prompt (given the question + proposed ontologies)
    """

    def __init__(
        self,
        model: str,
        api_url: str = API_URL,
        api_token: str = API_TOKEN,
        gen_task_path: str = DEFAULT_QUERY_GENERATION_TASK_PATH,
    ):
        self.model = model
        self.api_url = api_url
        self.api_token = api_token
        self.gen_task_path = gen_task_path

        if not self.api_token:
            raise ValueError(
                "Missing API token. Set COSY_API_TOKEN env var or pass api_token explicitly."
            )

        # Load prompt templates once
        with open(self.gen_task_path, "r", encoding="utf-8") as f:
            self._gen_template = f.read()

        self._headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

    def _print_bad_request_debug(self, payload, resp):
        """Print rich debug info only for 400 responses."""
        # Redact Authorization header
        safe_headers = dict(self._headers)
        if "Authorization" in safe_headers:
            safe_headers["Authorization"] = "Bearer ***redacted***"

        # Build readable blocks
        resp_text = ""
        try:
            resp_text = resp.text
        except Exception:
            resp_text = "<no response text>"

        print("\n=== LLM Bad Request (400) ===", file=sys.stderr)
        print(f"URL: {self.api_url}", file=sys.stderr)
        print(f"Model: {self.model}", file=sys.stderr)
        print(f"Status: {resp.status_code}", file=sys.stderr)
        print(f"Headers: {json.dumps(safe_headers, ensure_ascii=False)}", file=sys.stderr)
        print("---- Prompt ----", file=sys.stderr)
        # payload['messages'][0]['content'] is your prompt
        try:
            print(payload["messages"][0]["content"], file=sys.stderr)
        except Exception:
            print("<unable to print prompt>", file=sys.stderr)
        print("---- Payload ----", file=sys.stderr)
        try:
            print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr)
        except Exception:
            print("<unable to serialize payload>", file=sys.stderr)
        print("---- Server Response Body ----", file=sys.stderr)
        print(resp_text, file=sys.stderr)
        print("==== End 400 Debug ====\n", file=sys.stderr)
    
    def _call_llm(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
        }
        resp = None
        try:
            resp = requests.post(self.api_url, headers=self._headers, json=payload, timeout=300)
            # If 400, dump debug info *before* raising
            if resp.status_code == 400:
                self._print_bad_request_debug(payload, resp)
            resp.raise_for_status()
        except requests.exceptions.HTTPError:
            # If it's a 400 and we didn't hit the branch above for some reason, print now
            if resp is not None and resp.status_code == 400:
                self._print_bad_request_debug(payload, resp)
            # Re-raise so upstream behavior (retry/traceback) stays unchanged
            raise
        
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    @retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=5, max=40),
    retry=retry_if_exception_type((requests.exceptions.RequestException, ValueError)),
    reraise=True,
    before_sleep=_log_retry,
    )
    def generate_query(self, question: str, proposed_ontologies, input_descriptions = False) -> dict:
        """
        Build and return the final structured query (dict).
        `proposed_ontologies` should be a list of ontology names you've already selected.
        """
        print(f"Generate Question: {question}")
        if not isinstance(proposed_ontologies, (list, tuple)) or not all(
            isinstance(o, (list, tuple)) and len(o) >= 1 for o in proposed_ontologies
            ):
            raise TypeError('proposed_ontologies must be like: [["GO","..."], ["ChEBI","..."]]')

        # Normalize and keep tuples aligned: (name, description, unit, allowed_values)
        entries = []
        seen = set()
        for o in proposed_ontologies:
            name = str(o[0]).strip()
            if not name or name in seen:
                continue
            seen.add(name)
            desc = "" if len(o) < 2 or o[1] is None else str(o[1]).strip()
            meta = o[2] if len(o) > 2 and isinstance(o[2], dict) else {}
            unit = meta.get("unit")
            allowed_vals = meta.get("allowed_values")
            entries.append((name, desc, unit, allowed_vals))

        # {{ONTOLOGY_NAMES}} as markdown bullet list (original order preserved)
        ontologies_md = "\n".join(f"- {name}" for name, _, _, _ in entries)

        # {{ONTOLOGY_DESCRIPTIONS}}
        if input_descriptions:
            lines = [
                "To help you identifying the correct ontologies you can use the provided descriptions for the proposed ontologies:"
            ]
            lines += [f"{name}: {desc}" for name, desc, _, _ in entries if desc]
            lines.append(
                "Remember for the final query to use the exact and entire ontology name only, and not any description!"
            )
            desc_block = "\n".join(lines)
        else:
            desc_block = ""

        # {{ONTOLOGY_ALLOWED_SCALES}}
        scale_list = []
        for name, _, unit, allowed_vals in entries:
            if unit:
                scale_list.append(f"{name}: Corresponding unit for measurement is: {unit}")
            if allowed_vals:
                scale_list.append(f"{name}: When selected value has to be one of these: {allowed_vals}")
        scale_block = "\n".join(f"- {scale}" for scale in scale_list)


        # --- Generation pass ---
        gen_prompt = (
            self._gen_template.replace("{{DATABASE SCHEMA}}", ontologies_md)
            .replace("{{QUESTION}}", question)
            .replace("{{ONTOLOGY_DESCRIPTIONS}}", desc_block)
            .replace("{{ONTOLOGY_ALLOWED_SCALES}}", scale_block)
        )
        print(gen_prompt)
        gen_content = self._call_llm(gen_prompt)
        initial_query = _extract_json_from_content(gen_content)
        _normalize_time_filter(initial_query)
        
        return initial_query