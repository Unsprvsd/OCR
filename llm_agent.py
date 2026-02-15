import json
import requests
import re
from abc import ABC, abstractmethod

class LLMProvider(ABC):
    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        pass

class OllamaProvider(LLMProvider):
    def __init__(self, model="llama3.1", url="http://localhost:11434/api/generate"):
        self.model = model
        self.url = url

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        prompt = f"{system_prompt}\n\nUser Input: {user_prompt}"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }
        try:
            response = requests.post(self.url, json=payload, timeout=60)
            response.raise_for_status()
            return response.json().get("response", "")
        except Exception as e:
            raise Exception(f"Ollama provider error: {e}")

class AIAgent:
    def __init__(self, provider: LLMProvider = None):
        self.provider = provider or OllamaProvider()
        self.system_prompt = """
You are an expert OCR data parser. Your task is to take raw, messy OCR text from a shopping receipt and convert it into a valid JSON object.

Target JSON Structure:
{
    "store_name": "string",
    "date": "DD/MM/YYYY",
    "items": [
        {
            "name": "string",
            "price": float
        }
    ],
    "discounts": [
        {
            "name": "string",
            "amount": float
        }
    ],
    "total_expenditure": float
}

Rules:
1. Extract the store name accurately (look for prominent names at the top like 'MIGROS').
2. Format dates as DD/MM/YYYY (ignore hours/minutes).
3. Thoroughly list ALL items. Some items are preceded by a weight and rate (e.g., '0.440KGX89,95TL/KG'). Capture the item name clearly.
4. Prices often follow the item name or its description. Look for numbers like '*39,58' or '21,95'.
5. If there are discounts (marked by negative signs '-' like '-48.00' or keywords like 'iNDiRiMLER', 'SECAL'), list them in the 'discounts' array with a negative amount.
6. 'total_expenditure' must be the final amount paid (labeled as 'TOPLAM').
7. Do NOT include 'ALISVERIS POSETI' (shopping bag) in the items list.
8. If a value is missing or unreadable, use null. 
9. Return ONLY the JSON object. No preamble or explanation.
"""

    def process_receipt(self, ocr_text: str) -> dict:
        try:
            raw_response = self.provider.generate(self.system_prompt, ocr_text)
            # Find JSON block if LLM added extra text (though we told it not to)
            json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))
            return json.loads(raw_response)
        except Exception as e:
            print(f"Error processing receipt with AI: {e}")
            return None

if __name__ == "__main__":
    # Quick test
    test_text = "TICARET\n21/01/2026\nROKA DEMET *21.95\nMIGROS ICME SUTU *38.75\nTOPLAM *60.70"
    agent = AIAgent()
    result = agent.process_receipt(test_text)
    print(json.dumps(result, indent=4))
