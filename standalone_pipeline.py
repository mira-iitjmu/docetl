#!/usr/bin/env python3
"""
Standalone DocETL Pipeline with Local Gemma LLM
===============================================

This is a self-contained version of the DocETL pipeline that can run on Ray cluster.
"""

import json
import os
import torch
from typing import List, Dict, Any
from docetl.operations.utils.llm import LLMResult

# Local Gemma LLM implementation
class LocalGemmaLLM:
    def __init__(
        self,
        model_name="google/gemma-3-1b-it",
        cache_dir="/tmp/hf_cache",
        device=None,
    ):
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"

        # Use full path to model directory
        model_path = "/data/hf_models/models--google--gemma-3-1b-it/snapshots/dcc83ea841ab6100d6b47a070329e1ba4cf78752"

        try:
            from transformers import GemmaTokenizer, AutoModelForCausalLM
            self.tokenizer = GemmaTokenizer.from_pretrained(
                model_path,
                local_files_only=True,
            )
        except Exception as e:
            print(f"Failed to load Gemma tokenizer directly: {e}")
            from transformers import AutoTokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                model_path,
                use_fast=False,
                local_files_only=True,
            )

        from transformers import AutoModelForCausalLM
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            local_files_only=True,
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
        )

        self.model.to(device)
        self.model.eval()
        self.device = device

    def __call__(self, messages):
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

# Local LLM Adapter
class LocalLLMAdapter:
    def __init__(self, local_llm):
        self.local_llm = local_llm

    def call_llm(
        self,
        model: str,
        op_type: str,
        messages: List[Dict],
        output_schema=None,
        **kwargs,
    ):
        text = self.local_llm(messages)
        return LLMResult(
            response={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": text,
                        }
                    }
                ]
            },
            total_cost=0.0,
            validated=True,
        )

def main():
    print("Starting DocETL pipeline with local Gemma LLM...")

    # Initialize the local LLM
    print("Loading Gemma model...")
    gemma = LocalGemmaLLM()

    # Create adapter
    adapter = LocalLLMAdapter(gemma)

    # Load input data
    print("Loading input data...")
    with open("input.json", "r") as f:
        docs = json.load(f)

    print(f"Processing {len(docs)} documents...")

    # Process each document
    results = []
    for i, doc in enumerate(docs):
        print(f"Processing document {i+1}/{len(docs)}...")

        # Create the prompt
        prompt = f"Summarize the following text in one sentence:\n{doc['text']}"

        # Call the LLM
        messages = [{"role": "user", "content": prompt}]
        result = adapter.call_llm("gemma", "map", messages)

        # Extract the response
        summary = result.response["choices"][0]["message"]["content"]

        # Create output document
        output_doc = {
            "text": doc["text"],
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": summary,
                    }
                }
            ]
        }
        results.append(output_doc)

    # Save output
    print("Saving results...")
    with open("output.json", "w") as f:
        json.dump(results, f, indent=2)

    print("Pipeline completed successfully!")
    print(f"Results saved to output.json")

if __name__ == "__main__":
    main()
