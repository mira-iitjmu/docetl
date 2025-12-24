# local_llm_adapter.py
from typing import List, Dict
from docetl.operations.utils.llm import LLMResult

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
        """
        Mimics DocETL's call_llm signature.
        """
        text = self.local_llm(messages)

        # Return LLMResult object as expected by DocETL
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
            total_cost=0.0,  # Local model, no API cost
            validated=True,   # Assume local model output is valid
        )
