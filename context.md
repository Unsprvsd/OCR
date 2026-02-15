# Project Context: OCR Receipt Reader

## Current Goal
Develop a high-performance local OCR system specifically optimized for Turkish retail receipts. The system should extract raw text from images (JPEG/PNG) and parse it into a structured JSON format containing store name, date, items (with weights/prices), and total expenditure, with special handling for Turkish split-line formatting and discounts.

## Architecture
- **OCR Engine (`ocr_agent.py`)**: Utilizes **Ollama Vision** (`llama3.2-vision`) for high-accuracy text extraction and direct JSON structuring. `EasyOCR` is available as a fallback.
- **Parsing Logic (`parser.py`)**: A dedicated Turkish parser that:
    - Merges multi-line items (e.g., weight/price on one line, name on the next).
    - Identifies and subtracts discounts (e.g., "SECAL" promos) from item prices.
    - Normalizes dates and currency (converting commas to dots).
    - Identifies store name and total expenditure using fuzzy matching and proximity heuristics.
- **File Watcher Service (`process_batch.py`)**: A robust, state-aware service that:
    - Continuously watches `input/` for new images.
    - Moves successfully processed items to `processed/`.
    - Moves failed items to `error/` to prevent retry loops.
    - Generates `.txt` (raw) and `.json` (structured) files in `output/`.

## Important Constraints
- **Local Environment**: Must run on the user's machine (Windows). Currently verified for CPU; GPU support is a future target but not mandated for the core logic.
- **Turkish OCR Typo Handling**: The parser must account for common OCR misreadings (e.g., "TICAREI" instead of "TICARET").
- **Encoding**: All inputs/outputs must maintain UTF-8 integrity to avoid charmap errors with Turkish characters.
- **Source of Truth**: The `parser.py` logic is the primary focus for accuracy, especially the line-merging and discount-subtraction rules.
- **Noise Filtering**: Automatically exclude meta-items like "ALISVERIS POSETI" (shopping bags) from the items list.
