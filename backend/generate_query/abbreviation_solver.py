import requests, json, re, ast
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import os

API_URL = os.environ["API_URL"]
API_TOKEN = os.environ["API_TOKEN"]
INSTRUCTIONS_PATH = "var/abbreviation_solver/abbreviation-solver.md"

class SynonymAbbreviationPreprocessor:
    def __init__(self, model: str):
        self.model = model

    def _load_instructions(self):
        with open(INSTRUCTIONS_PATH, 'r', encoding='utf-8') as f:
            return f.read()

    def _safe_parse(self, content: str):
        """
        Robustly parse model output into a Python object.
        Strategy:
        1) Remove <think>...</think> sections.
        2) Prefer the last JSON object/array in the text.
        3) Try json.loads, then ast.literal_eval.
        Raises ValueError with helpful context if all attempts fail.
        """
        # 1) Drop hidden reasoning blocks if present
        cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

        # Helper: try several candidates in order
        candidates = []

        # 2a) If there are fenced code blocks, prefer the LAST one
        code_blocks = re.findall(r"```(?:json|python|py)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
        if code_blocks:
            candidates.append(code_blocks[-1].strip())

        # 2b) Grab the last {...} or [...] span (non-greedy from the end)
        def last_bracket_span(text, opener, closer):
            start = text.rfind(opener)
            end = text.rfind(closer)
            if start != -1 and end != -1 and end > start:
                return text[start:end+1].strip()
            return None

        for opener, closer in (("{", "}"), ("[", "]")):
            span = last_bracket_span(cleaned, opener, closer)
            if span:
                candidates.append(span)

        # 2c) Fall back to the whole cleaned text
        candidates.append(cleaned)

        last_err = None
        for cand in candidates:
            # Try strict JSON first
            try:
                return json.loads(cand)
            except Exception:
                pass
            # Then permissive Python literal (handles single quotes)
            try:
                return ast.literal_eval(cand)
            except Exception:
                pass

        return None



    def _call_api(self, instructions: str, keyphrase: str):
        headers = {
            'Authorization': f'Bearer {API_TOKEN}',
            'Content-Type': 'application/json'
        }

        messages = [
            {"role": "system", "content": instructions},
            {"role": "user", "content": f'Text: "{keyphrase}"'}
        ]
        payload = {"model": self.model, "messages": messages}
        response = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        return response.json()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=5, max=20),
        retry=retry_if_exception_type((requests.exceptions.RequestException, ValueError)),
        reraise=True
    )
    def extract_synonyms_detect_abbreviations(self, keyphrase: str):
        instructions = self._load_instructions()
        result_json = self._call_api(instructions, keyphrase)
        content = result_json['choices'][0]['message']['content']
        return self._safe_parse(content)