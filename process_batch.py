import os
import time
import shutil
import sys
import json
import logging
import subprocess
from datetime import datetime
from parser import parse_receipt_text
from app.services.expense_service import create_expense
from app.db.base import SessionLocal

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("ocr_service.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

INPUT_DIR = "input"
OUTPUT_DIR = "output"
PROCESSED_DIR = "processed"
ERROR_DIR = "error"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}

def ensure_dirs():
    for d in [INPUT_DIR, OUTPUT_DIR, PROCESSED_DIR, ERROR_DIR]:
        os.makedirs(d, exist_ok=True)

def get_unique_filename(directory, filename):
    """Avoids overwriting files in processed/error dirs by appending timestamp."""
    base, ext = os.path.splitext(filename)
    counter = 1
    new_filename = filename
    while os.path.exists(os.path.join(directory, new_filename)):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_filename = f"{base}_{timestamp}_{counter}{ext}"
        counter += 1
    return new_filename

def process_file(filepath):
    import uuid
    
    filename = os.path.basename(filepath)
    try:
        logging.info(f"Processing: {filename}")
        
        # Explicitly set UTF-8 for subprocess environment
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        
        # Generate unique ID for this processing event
        proc_id = str(uuid.uuid4())
        output_txt_path = os.path.join(OUTPUT_DIR, f"{proc_id}.txt")
        output_json_path = os.path.join(OUTPUT_DIR, f"{proc_id}.json")
        
        # 1. Run OCR Agent with specific output path
        # We need to update ocr_agent.py to accept --output argument (which we did).
        # We pass the full path to avoid ambiguity.
        ocr_cmd = [sys.executable, "ocr_agent.py", filepath, "--engine", "ollama_vision", "--output", output_txt_path]
        
        ocr_result = subprocess.run(
            ocr_cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            env=env
        )

        if ocr_result.returncode != 0:
            raise Exception(f"OCR Agent Failed (code {ocr_result.returncode}):\nSTDOUT: {ocr_result.stdout}\nSTDERR: {ocr_result.stderr}")

        if not os.path.exists(output_txt_path):
            raise FileNotFoundError(f"OCR output file not found: {output_txt_path}")

        # 2. Run Parser
        with open(output_txt_path, 'r', encoding='utf-8') as f:
            raw_text = f.readlines()
        
        parsed_data = parse_receipt_text(raw_text)
        
        # Add metadata about original file
        parsed_data["_source_file"] = filename
        
        with open(output_json_path, 'w', encoding='utf-8') as f:
            json.dump(parsed_data, f, indent=4, ensure_ascii=False)
            
        # 3. Save to Database
        try:
            db = SessionLocal()
            # Convert date string to datetime object
            date_str = parsed_data.get("date", "")
            date_obj = None
            if date_str and date_str != "Unknown":
                try:
                    # Try common formats
                    date_obj = datetime.strptime(date_str, "%d/%m/%Y")
                except ValueError:
                    try:
                        date_obj = datetime.strptime(date_str, "%d.%m.%Y")
                    except ValueError:
                        logging.warning(f"Could not parse date: {date_str}")
            
            # Map keys to match DB model (vendor_name, total_amount, etc.)
            db_payload = {
                "vendor_name": parsed_data.get("store_name", "Unknown"),
                "date": date_obj if date_obj else datetime.now(),
                "total_amount": float(parsed_data.get("total_expenditure", 0.0)),
                "raw_text": "".join(raw_text),
                "parsed_json": parsed_data,
                "items": []
            }
            
            for item in parsed_data.get("items", []):
                db_payload["items"].append({
                    "product_name": item.get("name", "Unknown"),
                    "total_price": float(item.get("price", 0.0)),
                    "quantity": float(item.get("weight", 1.0)),  # Some receipts use weight as quantity
                    "unit": "kg" if item.get("weight") else "ad",
                    "unit_price": None # Optional
                })
            
            # Save
            create_expense(db, db_payload)
            logging.info(f"Saved to Database and Synced to Sheets: {filename}")
            
        except Exception as db_e:
            logging.error(f"Database Error for {filename}: {db_e}")
            # We do NOT return False here, because the OCR/Parsing was successful.
            # The file should still be moved to processed.
        finally:
            if 'db' in locals() and db:
                db.close()

        logging.info(f"Success: {filename} -> {output_json_path}")
        return True

    except Exception as e:
        logging.error(f"Failed to process {filename}: {str(e)}")
        return False

def move_file(filepath, dest_dir):
    filename = os.path.basename(filepath)
    dest_name = get_unique_filename(dest_dir, filename)
    dest_path = os.path.join(dest_dir, dest_name)
    shutil.move(filepath, dest_path)
    logging.info(f"Moved {filename} to {dest_dir}/")

def main():
    ensure_dirs()
    logging.info("OCR Processing Service Started...")

    # List valid files
    files = [f for f in os.listdir(INPUT_DIR) if os.path.splitext(f.lower())[1] in EXTENSIONS]
    
    if not files:
        logging.info("No files found in the input directory. Shutting down.")
        return

    logging.info(f"Found {len(files)} files to process.")

    for filename in files:
        filepath = os.path.join(INPUT_DIR, filename)
        
        # Check if file is ready (not currently being written to)
        try:
            with open(filepath, 'rb'): pass
        except IOError:
            logging.warning(f"File {filename} is busy or inaccessible. Skipping.")
            continue

        # DUPLICATE PREVENTION: Check if file already exists in processed or error folders
        if os.path.exists(os.path.join(PROCESSED_DIR, filename)) or \
           os.path.exists(os.path.join(ERROR_DIR, filename)):
            logging.info(f"Skipping duplicate file: {filename} (Already in handled folders)")
            # Decision: We should move it out of input if it's a known duplicate
            # to prevent infinite loop/noise. Let's move it to a 'duplicates' folder if it exists,
            # or just leave it? User said "ignore". Ignoring in a loop would be noisy.
            # Best to move it to a 'processed' (which might rename it) or just delete if it's truly identical.
            # Let's move it to PROCESSED which handles unique naming if it already exists there.
            move_file(filepath, PROCESSED_DIR)
            continue

        success = process_file(filepath)
        
        if success:
            move_file(filepath, PROCESSED_DIR)
        else:
            move_file(filepath, ERROR_DIR)
            
    logging.info("Batch processing complete. Shutting down.")

if __name__ == "__main__":
    main()
