# local_llm.py
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, GemmaTokenizer

class LocalGemmaLLM:
    def __init__(
        self,
        model_name="google/gemma-3-1b-it",
        cache_dir="/data/hf_models",
        device=None,
    ):
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"

        # Use full path to model directory to avoid resolution issues
        model_path = "/data/hf_models/models--google--gemma-3-1b-it/snapshots/dcc83ea841ab6100d6b47a070329e1ba4cf78752"

        # Try to load Gemma tokenizer directly to avoid conversion issues
        try:
            self.tokenizer = GemmaTokenizer.from_pretrained(
                model_path,
                local_files_only=True,
            )
        except Exception as e:
            print(f"Failed to load Gemma tokenizer directly: {e}")
            # Fallback to AutoTokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                model_path,
                use_fast=False,
                local_files_only=True,
            )

        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            local_files_only=True,       # ensures no download
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
        )

        self.model.to(device)
        self.model.eval()
        self.device = device

    def __call__(self, messages, **kwargs):
        prompt = messages[-1]["content"]

        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        ).to(self.device)

        with torch.no_grad():
            output = self.model.generate(
                **inputs,
                max_new_tokens=128,
            )

        return self.tokenizer.decode(
            output[0],
            skip_special_tokens=True,
        )
