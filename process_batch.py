import os
import subprocess
import sys
import json
import argparse
from llm_agent import AIAgent

def main():
    parser = argparse.ArgumentParser(description="Process receipt images in batch.")
    parser.add_argument("--use-llm", action="store_true", help="Use AI agent for structured extraction")
    parser.add_argument("--gpu", action="store_true", help="Use GPU for OCR if available")
    parser.add_argument("--engine", default="easyocr", choices=["easyocr", "paddleocr", "ollama_vision"], help="OCR engine to use (default: easyocr)")
    args = parser.parse_args()

    input_dir = "input"
    output_dir = "output"
    
    if not os.path.exists(input_dir):
        print(f"Error: Input directory '{input_dir}' not found.")
        sys.exit(1)
        
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    # Supported image extensions
    valid_extensions = ('.jpg', '.jpeg', '.png')
    
    images = [f for f in os.listdir(input_dir) if f.lower().endswith(valid_extensions)]
    
    if not images:
        print(f"No valid images found in '{input_dir}'.")
        return
        
    print(f"Found {len(images)} images to process.")
    print(f"Using OCR Engine: {args.engine}")
    
    # Initialize AI Agent if requested
    llm_agent = AIAgent() if args.use_llm else None
    
    # Detect the best python interpreter to use for OCR
    # EasyOCR -> Original venv (3.14)
    # PaddleOCR -> venv312 (3.12)
    if args.engine == "paddleocr":
        ocr_python = os.path.join(os.getcwd(), "venv312", "Scripts", "python.exe")
        if not os.path.exists(ocr_python):
            print(f"Error: PaddleOCR environment (venv312) not found at {ocr_python}")
            sys.exit(1)
    else:
        venv_python = os.path.join(os.getcwd(), "venv", "Scripts", "python.exe")
        ocr_python = venv_python if os.path.exists(venv_python) else sys.executable
    
    print(f"Using interpreter for OCR: {ocr_python}")
    
    # Ensure UTF-8 for output
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    
    for image_name in images:
        input_path = os.path.join(input_dir, image_name)
        output_name = os.path.splitext(image_name)[0] + ".txt"
        output_path = os.path.join(output_dir, output_name)
        
        print(f"Processing '{image_name}'...")
        
        ocr_args = [ocr_python, "ocr_agent.py", input_path, "--engine", args.engine]
        if args.gpu:
            ocr_args.append("--gpu")

        try:
            # Run ocr_agent.py as a subprocess to keep output separate and controlled
            result = subprocess.run(
                ocr_args,
                capture_output=True,
                text=True,
                encoding='utf-8',
                env=env
            )
            
            if result.returncode == 0:
                # Extract text between markers
                content = result.stdout
                if "--- Extracted Text ---" in content and "----------------------" in content:
                    extracted_text = content.split("--- Extracted Text ---")[1].split("----------------------")[0].strip()
                else:
                    extracted_text = content.strip()
                
                # Save raw text
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(extracted_text)
                
                # Parse to JSON
                receipt_data = None
                
                # Check if engine already provided JSON (Unified Vision-JSON approach)
                if "__JSON_START__" in extracted_text and "__JSON_END__" in extracted_text:
                    try:
                        json_str = extracted_text.split("__JSON_START__")[1].split("__JSON_END__")[0].strip()
                        receipt_data = json.loads(json_str)
                        print(f"   [OK] Direct JSON extracted from engine.")
                    except Exception as je:
                        print(f"   [ERROR] Failed to parse direct JSON from engine: {je}")

                if receipt_data is None and llm_agent:
                    print(f"   -> Attempting AI structuring with Ollama...")
                    try:
                        receipt_data = llm_agent.process_receipt(extracted_text)
                        if receipt_data:
                            print(f"   [OK] AI structuring successful.")
                        else:
                            print(f"   [WARN] AI agent returned None. Check Ollama connectivity or logs.")
                    except Exception as e:
                        print(f"   [ERROR] AI agent crashed: {e}")
                
                # Fallback to manual parser if LLM failed or not used
                if receipt_data is None:
                    print(f"   -> Using manual parser (fallback or default)...")
                    try:
                        from parser import parse_receipt_text
                        lines = extracted_text.splitlines()
                        receipt_data = parse_receipt_text(lines)
                        if receipt_data:
                            print(f"   [OK] Manual parsing successful.")
                    except Exception as pe:
                        print(f"   [ERROR] Manual parsing failed: {pe}")
                
                if receipt_data:
                    json_output_path = os.path.splitext(output_path)[0] + ".json"
                    try:
                        with open(json_output_path, "w", encoding="utf-8") as f:
                            json.dump(receipt_data, f, indent=4, ensure_ascii=False)
                        print(f"   [DONE] Saved JSON to {os.path.basename(json_output_path)}")
                    except Exception as se:
                        print(f"   [ERROR] Failed to save JSON file: {se}")
                else:
                    print(f"   [FAIL] No structured data generated for '{image_name}'.")
            else:
                print(f"Error processing '{image_name}' (OCR stage): {result.stderr}")
                
        except Exception as e:
            print(f"Failed to process '{image_name}': {e}")

if __name__ == "__main__":
    main()
