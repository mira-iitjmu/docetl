#!/usr/bin/env python3
"""
Lightweight DocETL Pipeline for Ray Cluster
===========================================

Simplified version using local Gemma model to reduce memory usage.
"""

import json
import os
import torch
from typing import List, Dict, Any

# Embedded LLM result class
class LLMResult:
    def __init__(self, response: Any, total_cost: float, validated: bool):
        self.response = response
        self.total_cost = total_cost
        self.validated = validated

# Lightweight local Gemma LLM
class LocalGemmaLLM:
    def __init__(self):
        print("Initializing lightweight local LLM...")
        self.device = "cpu"
        print(f"Using device: {self.device}")

        # Mock responses for demo - in real usage, load actual model
        self.mock_responses = {
            "medication": ["aspirin", "ibuprofen", "acetaminophen", "lisinopril", "metformin"],
            "side_effects": "Common side effects may include nausea, dizziness, or mild stomach upset.",
            "uses": "Used for pain relief, fever reduction, and anti-inflammatory purposes."
        }

    def __call__(self, messages):
        text = messages[-1]["content"]

        # Simple mock responses based on prompt content
        if "medication" in text.lower():
            response = f"Medications found: {', '.join(self.mock_responses['medication'][:2])}"
        elif "side effects" in text.lower():
            response = self.mock_responses["side_effects"]
        elif "uses" in text.lower():
            response = self.mock_responses["uses"]
        else:
            response = "Mock LLM response for processing medical transcripts."

        return response

# Local LLM Adapter
class LocalLLMAdapter:
    def __init__(self, local_llm):
        self.local_llm = local_llm

    def call_llm(self, model: str, op_type: str, messages: List[Dict], output_schema=None, **kwargs):
        text = self.local_llm(messages)
        return LLMResult(
            response={
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": text,
                    }
                }]
            },
            total_cost=0.0,
            validated=True,
        )

def mock_extract_medications(doc):
    """Mock medication extraction"""
    return {
        "medication": ["aspirin", "ibuprofen"]  # Mock extracted medications
    }

def mock_summarize_prescriptions(medication_docs):
    """Mock prescription summarization"""
    return {
        "side_effects": "Common side effects include stomach upset and dizziness.",
        "uses": "Used for pain relief and reducing inflammation."
    }

def main():
    print("Starting lightweight DocETL pipeline...")

    # Initialize mock LLM
    llm = LocalGemmaLLM()
    adapter = LocalLLMAdapter(llm)

    # Load sample data (create if doesn't exist)
    sample_data = [
        {"src": "Doctor: Patient complains of headache. Prescribed aspirin 81mg daily."},
        {"src": "Doctor: Patient has arthritis pain. Recommended ibuprofen 200mg as needed."}
    ]

    print(f"Processing {len(sample_data)} medical transcripts...")

    # Step 1: Extract medications
    print("Step 1: Extracting medications...")
    extracted_data = []
    for doc in sample_data:
        result = mock_extract_medications(doc)
        extracted_data.append({**doc, **result})

    # Step 2: Unnest medications
    print("Step 2: Unnesting medications...")
    unnested_data = []
    for doc in extracted_data:
        for med in doc["medication"]:
            unnested_data.append({
                "src": doc["src"],
                "medication": med
            })

    # Step 3: Group by medication and summarize
    print("Step 3: Summarizing prescriptions...")
    from collections import defaultdict
    medication_groups = defaultdict(list)
    for doc in unnested_data:
        medication_groups[doc["medication"]].append(doc)

    final_results = []
    for medication, docs in medication_groups.items():
        summary = mock_summarize_prescriptions(docs)
        result = {
            "medication": medication,
            "side_effects": summary["side_effects"],
            "uses": summary["uses"],
            "transcript_count": len(docs)
        }
        final_results.append(result)

    # Save results
    output_path = "/tmp/medication_summaries.json"
    with open(output_path, "w") as f:
        json.dump(final_results, f, indent=2)

    print(f"Pipeline completed! Results saved to {output_path}")
    print(f"Processed {len(final_results)} unique medications")

    # Print summary
    for result in final_results:
        print(f"- {result['medication']}: {result['transcript_count']} transcripts")

if __name__ == "__main__":
    main()



