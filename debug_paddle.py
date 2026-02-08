import os
import sys

# CRITICAL: Set stability flags BEFORE importing paddle
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
os.environ["FLAGS_use_onednn"] = "0"
os.environ["FLAGS_enable_pir_api"] = "0"
os.environ["FLAGS_enable_executor_v2"] = "0"
os.environ["FLAGS_enable_new_executor"] = "0"
os.environ["FLAGS_allocator_strategy"] = "naive_best_fit"

try:
    from paddleocr import PaddleOCR
    import logging
    # Disable paddle's internal logging to see just our output
    logging.getLogger("ppocr").setLevel(logging.ERROR)
    
    print("Initializing PaddleOCR...")
    ocr = PaddleOCR(lang='tr')
    
    image_path = "input/WhatsApp Image 2026-02-05 at 23.03.32 (1).jpeg"
    print(f"Running OCR on {image_path}...")
    
    result = ocr.ocr(image_path)
    
    print("\n--- PADDLE OCR RESULTS ---")
    if result and result[0]:
        for line in result[0]:
            text = line[1][0]
            conf = line[1][1]
            print(f"{text} (conf: {conf:.2f})")
    else:
        print("No text detected or empty result.")
    print("--------------------------")

except Exception as e:
    print(f"\n[CRASH] PaddleOCR failed: {e}")
