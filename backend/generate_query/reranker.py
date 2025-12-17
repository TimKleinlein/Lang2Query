#https://github.com/ollama/ollama/issues/2415

# Requires: transformers>=4.51.0, torch
import torch
from typing import List, Tuple
from transformers import AutoTokenizer, AutoModelForCausalLM


class Reranker:
    """
    Reranks (key_phrase, UMLS concept) pairs using a Qwen Reranker model.
    The prompt is tailored to:
      - Query   := key phrase extracted from a clinical question
      - Document:= UMLS concept with Name + Description
    Returns a probability score in [0, 1] for "yes".
    """

    def __init__(self, model_name: str = "Qwen/Qwen3-Reranker-0.6B", max_length: int = 8192):
        self.model_name = model_name
        self.max_length = max_length

        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(self.model_name).eval()

        # Device
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device)

        # Target token ids
        self.token_true_id = self.tokenizer.convert_tokens_to_ids("yes")
        self.token_false_id = self.tokenizer.convert_tokens_to_ids("no")

        # Prompt pieces (keep the model-expected format)
        self.prefix = (
            '<|im_start|>system\n'
            'Judge whether the Document meets the requirements based on the Query and the Instruct provided. '
            'Note that the answer can only be "yes" or "no".<|im_end|>\n'
            '<|im_start|>user\n'
        )
        self.suffix = '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
        self.prefix_tokens = self.tokenizer.encode(self.prefix, add_special_tokens=False)
        self.suffix_tokens = self.tokenizer.encode(self.suffix, add_special_tokens=False)

        # Instruction (your adjusted task)
        self.instruction = (
            "Given a clinical key phrase and a candidate UMLS concept (name and description), "
            'determine if the concept matches the meaning of the key phrase. Answer only "yes" or "no".'
        )

    @staticmethod
    def _format_user_block(instruction: str, key_phrase: str, name: str, description: str) -> str:
        """
        Build the <Instruct>/<Query>/<Document> block.
        Document is the UMLS concept name + description only.
        """
        if description == "":
            doc = f"{name}"
        else:
            doc = f"Name: {name}\nDescription: {description}"
        return f"<Instruct>: {instruction}\n<Query>: {key_phrase}\n<Document>: {doc}"

    def _build_texts(self, pairs: List[Tuple[str, str, str]]) -> List[str]:
        """
        Convert (key_phrase, name, description) triplets to full prompt strings.
        """
        texts = []
        for key_phrase, name, description in pairs:
            user_block = self._format_user_block(self.instruction, key_phrase, name, description)
            full_text = self.prefix + user_block + self.suffix
            texts.append(full_text)
        return texts

    def _tokenize(self, user_blocks: List[str]):
        """
        Tokenize with truncation to leave room for prefix/suffix, pad, move to device.
        We follow the same structure as your reference code.
        """
        # Tokenize only the user blocks (without prefix/suffix) first
        enc = self.tokenizer(
            user_blocks,
            padding=False,
            truncation="longest_first",
            return_attention_mask=False,
            max_length=self.max_length - len(self.prefix_tokens) - len(self.suffix_tokens),
        )

        # Add prefix/suffix tokens
        input_ids = []
        for ids in enc["input_ids"]:
            input_ids.append(self.prefix_tokens + ids + self.suffix_tokens)

        # Pad to tensors
        inputs = {"input_ids": input_ids}
        inputs = self.tokenizer.pad(inputs, padding=True, return_tensors="pt", max_length=self.max_length)
        for k in inputs:
            inputs[k] = inputs[k].to(self.device)
        return inputs

    @torch.no_grad()
    def _score_logits(self, inputs) -> List[float]:
        """
        Mirror your compute_logits: read logits at the next token,
        take softmax over ["no", "yes"], return P("yes").
        """
        logits = self.model(**inputs).logits[:, -1, :]  # (batch, vocab)
        true_vec = logits[:, self.token_true_id]
        false_vec = logits[:, self.token_false_id]
        pair = torch.stack([false_vec, true_vec], dim=1)  # [no, yes]
        log_probs = torch.nn.functional.log_softmax(pair, dim=1)
        scores = log_probs[:, 1].exp().tolist()
        return scores

    def rerank_pair(self, key_phrase: str, concept_name: str, concept_description: str) -> float:
        """
        Score a single (key_phrase, concept) triple -> probability in [0,1].
        """
        # Build only the user block (without prefix/suffix) for token budget handling
        user_block = self._format_user_block(self.instruction, key_phrase, concept_name, concept_description)
        inputs = self._tokenize([user_block])
        score = self._score_logits(inputs)[0]
        return float(score)

    def rerank_pairs(self, pairs: List[Tuple[str, str, str]]) -> List[float]:
        """
        Batch score multiple (key_phrase, concept_name, concept_description) triplets.
        """
        # Build user blocks once, then tokenize & score in batch for speed
        user_blocks = [
            self._format_user_block(self.instruction, kp, nm, desc) for (kp, nm, desc) in pairs
        ]
        inputs = self._tokenize(user_blocks)
        return [float(s) for s in self._score_logits(inputs)]
