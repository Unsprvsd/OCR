import os
from abc import ABC, abstractmethod

class OCREngine(ABC):
    @abstractmethod
    def read_text(self, image_path: str, gpu: bool = False) -> list:
        pass

class EasyOCREngine(OCREngine):
    def __init__(self, languages=['tr', 'en']):
        self.languages = languages
        self.reader = None

    def _get_reader(self, gpu: bool):
        if self.reader is None:
            import easyocr
            print(f"Initializing EasyOCR reader with languages: {self.languages} (GPU={gpu})...")
            self.reader = easyocr.Reader(self.languages, gpu=gpu)
        return self.reader

    def read_text(self, image_path: str, gpu: bool = False) -> list:
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        reader = self._get_reader(gpu)
        results = reader.readtext(image_path, detail=0)
        return results

class PaddleOCREngine(OCREngine):
    def __init__(self, use_angle_cls=True, lang='tr'):
        self.lang = lang
        self.use_angle_cls = use_angle_cls
        self.ocr = None

    def _get_ocr(self, gpu: bool):
        if self.ocr is None:
            try:
                from paddleocr import PaddleOCR
            except ImportError:
                print("Error: paddleocr not found. Make sure you are using the correct virtual environment (venv312).")
                raise
            
            # Suppress model source checks for faster startup
            os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
            
            print(f"Initializing PaddleOCR (lang={self.lang}, GPU={gpu})...")
            # PaddleOCR 2.7 stable arguments
            self.ocr = PaddleOCR(use_angle_cls=self.use_angle_cls, lang=self.lang, use_gpu=gpu, show_log=False)
        return self.ocr

    def read_text(self, image_path: str, gpu: bool = False) -> list:
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        ocr = self._get_ocr(gpu)
        result = ocr.ocr(image_path, cls=self.use_angle_cls)
        
        # PaddleOCR returns a list of lists: [[ [poly, (text, confidence)], ... ]]
        extracted_text = []
        if result and result[0]:
            for line in result[0]:
                text = line[1][0]
                extracted_text.append(text)
        return extracted_text

class OllamaVisionEngine(OCREngine):
    def __init__(self, model="llama3.2-vision", url="http://localhost:11434/api/generate"):
        self.model = model
        self.url = url

    def read_text(self, image_path: str, gpu: bool = False) -> list:
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        import base64
        import requests
        import json

        with open(image_path, "rb") as image_file:
            encoded_image = base64.b64encode(image_file.read()).decode('utf-8')

        # Refined prompt for better grouping and cleaner names
        prompt = """
Analyze this receipt image and extract the data into a valid JSON object.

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
    "total_expenditure": float
}

Rules for Extraction:
1. STORE NAME: Extract the main brand name (e.g., 'MIGROS').
2. DATE: Format as DD/MM/YYYY.
3. ITEMS: 
   - Item names are located to the LEFT of the price on the SAME HORIZONTAL LINE.
   - Extract the item name EXACTLY as it appears on that visual line.
   - VERBATIM: Do not change, translate, or replace any words. If it says 'ICIM SUT', extract 'ICIM SUT'. Do not change it to 'MIGROS SUT'.
   - Do NOT use headers like 'E-ARSIV', 'FATURA', 'TARIH', or 'SAAT' as item names.
   - IGNORE any item with a negative price (e.g., -10.00).
   - IGNORE any lines explicitly labeled as "Discount", "Indirim", or "Secal".
4. TOTAL: Ensure 'total_expenditure' matches the final 'TOPLAM' amount.
5. DISCOUNTS: DO NOT INCLUDE A "discounts" FIELD.
6. IGNORE: Do NOT include 'ALISVERIS POSETI' or 'POSET' in the items list.
7. FORMAT: Output ONLY the JSON. No preamble.
8. ACCURACY: Focus on what is printed on the same line as the price.
"""
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": [encoded_image],
            "stream": False,
            "format": "json"
        }

        print(f"Calling Ollama Vision ({self.model}) for direct JSON... this will take ~20 seconds.")
        try:
            # Dual-pass: Use EasyOCR for reliable raw text (store detection)
            # while LLM handles the complex structure.
            raw_lines = []
            try:
                easy_engine = EasyOCREngine()
                raw_lines = easy_engine.read_text(image_path, gpu=gpu)
            except Exception as e:
                print(f"Warning: EasyOCR pass failed (falling back to LLM-only): {e}")

            response = requests.post(self.url, json=payload, timeout=300)
            response.raise_for_status()
            json_response = response.json().get("response", "")
            
            # Combine the raw lines and the LLM JSON
            return raw_lines + ["__JSON_START__", json_response, "__JSON_END__"]
        except Exception as e:
            print(f"Error calling Ollama Vision: {e}")
            raise

def get_ocr_engine(engine_name="easyocr", **kwargs):
    if engine_name.lower() == "easyocr":
        return EasyOCREngine(**kwargs)
    elif engine_name.lower() == "paddleocr":
        return PaddleOCREngine(**kwargs)
    elif engine_name.lower() == "ollama_vision":
        return OllamaVisionEngine(**kwargs)
    else:
        raise ValueError(f"Unknown OCR engine: {engine_name}")

if __name__ == "__main__":
    # Test
    # engine = get_ocr_engine()
    # print(engine.read_text("test.jpg"))
    pass
