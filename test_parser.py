import json
from parser import parse_receipt_text

def test_manual_parser():
    text_path = r"c:\Users\YUNUS\Desktop\OCR\output\WhatsApp Image 2026-02-05 at 23.03.32 (1).txt"
    try:
        with open(text_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        print(f"Parsing {len(lines)} lines from {text_path}...")
        result = parse_receipt_text(lines)
        
        print("\n--- Parsed JSON Result ---")
        print(json.dumps(result, indent=4, ensure_ascii=False))
        
    except Exception as e:
        print(f"Error during test: {e}")

if __name__ == "__main__":
    test_manual_parser()
