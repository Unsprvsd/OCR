# 🧾 OllamaOCR Bill Reader

A smart, modular receipt scanner that converts images into structured JSON data using cutting-edge AI. Supporting **Ollama Vision (Llama 3.2)**, **PaddleOCR**, and **EasyOCR**.

## 🌟 Features
- **Premium Vision OCR**: Direct Image-to-JSON extraction using `llama3.2-vision`.
- **High-Accuracy Fallback**: Stable **PaddleOCR v2.7** integration for best-in-class character recognition.
- **Fast Mode**: Lightweight extraction using **EasyOCR**.
- **Turkish Optimization**: Fine-tuned prompts and OCR settings for Turkish grocery receipts (Migros, BİM, etc.).
- **Modular Design**: Easily switch engines via CLI flags.

## 🛠️ Setup

### 1. Prerequisites
- **Python**: 3.10+ (Main) and 3.12 (For PaddleOCR).
- **Ollama**: [Download Ollama](https://ollama.com/) and pull the models:
  ```bash
  ollama pull llama3.2-vision
  ollama pull llama3.1
  ```

### 2. Installation
Create your virtual environment and install the main dependencies:
```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

*(Optional) For PaddleOCR support:*
Create a Python 3.12 environment in `venv312` and run:
```bash
pip install -r requirements_paddle.txt
```

## 🚀 Usage

Place your receipt images in the `input/` folder.

### Run with Ollama Vision (Recommended)
This uses the vision model to extract and structure data in one clean step.
```bash
python process_batch.py --engine ollama_vision
```

### Run with PaddleOCR + AI Structuring
```bash
python process_batch.py --engine paddleocr --use-llm
```

### Run Fast Mode (EasyOCR)
```bash
python process_batch.py --engine easyocr
```

## 📂 Project Structure
- `ocr_engine.py`: Modular OCR implementation for different providers.
- `llm_agent.py`: AI Agent logic for text-to-JSON conversion.
- `process_batch.py`: Main entry point for batch processing.
- `input/`: Put your `.jpg` or `.png` files here.
- `output/`: Results will be saved as `.json` and `.txt`.

## 🤝 Contributing
Built with ❤️ by [Unsprvsd](https://github.com/Unsprvsd). Feel free to open issues or PRs!
