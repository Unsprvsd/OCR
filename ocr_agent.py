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
    parser.add_argument("--output", help="Optional path to save the extracted text.")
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

    print(f"Processing image: {image_path} with {args.engine}...")
    try:
        results = engine.read_text(image_path, gpu=args.gpu)
        
        # Determine output path if not provided
        output_path = args.output
        if not output_path:
            os.makedirs("output", exist_ok=True)
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            output_path = os.path.join("output", f"{base_name}.txt")

        # Clean lines and save
        clean_lines = []
        for line in results:
            if isinstance(line, str):
                clean_lines.append(line)
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(clean_lines))
        
        print(f"Extracted text saved to: {output_path}")

        print("\n--- Extracted Text ---\n")
        for line in clean_lines:
            print(line)
        print("\n----------------------\n")

    except Exception as e:
        print(f"Error during OCR execution: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
