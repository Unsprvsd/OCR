import argparse
import os
import sys
import io

# Speed up PaddleOCR startup
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

from ocr_engine import get_ocr_engine

# Force UTF-8 encoding for stdout/stderr to handle progress bars
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def main():
    parser = argparse.ArgumentParser(description="Extract text from receipt images using modular OCR engine.")
    parser.add_argument("image_path", help="Path to the receipt image (jpg or png).")
    parser.add_argument("--gpu", action="store_true", help="Use GPU if available")
    parser.add_argument("--engine", default="easyocr", help="OCR engine to use (default: easyocr)")
    args = parser.parse_args()

    image_path = args.image_path
    if not os.path.exists(image_path):
        print(f"Error: File not found: {image_path}")
        sys.exit(1)

    try:
        engine = get_ocr_engine(args.engine)
    except Exception as e:
        print(f"Error initializing OCR engine '{args.engine}': {e}")
        sys.exit(1)

    print(f"Processing image: {image_path} results with {args.engine}...")
    try:
        results = engine.read_text(image_path, gpu=args.gpu)
        
        print("\n--- Extracted Text ---\n")
        # Handle both standard text lists and our direct JSON marker list
        for line in results:
            print(line)
        print("\n----------------------\n")

    except Exception as e:
        print(f"Error during OCR execution: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
