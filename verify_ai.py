import sys
import subprocess

def check_dependencies():
    print("Checking dependencies...")
    try:
        import requests
        print("[OK] requests is installed.")
    except ImportError:
        print("[MISSING] requests is not installed. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])

def check_ollama():
    print("Checking Ollama availability...")
    import requests
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            print(f"[OK] Ollama is running. Available models: {[m['name'] for m in models]}")
            return True
        else:
            print(f"[ERROR] Ollama returned status {response.status_code}")
    except Exception as e:
        print(f"[ERROR] Ollama is not reachable: {e}")
    return False

def test_ai_agent():
    print("Testing AI Agent logic...")
    try:
        from llm_agent import AIAgent, OllamaProvider
        # We'll just check if the class can be instantiated and the prompt is correct
        agent = AIAgent()
        print("[OK] AIAgent instantiated.")
        print(f"System Prompt Length: {len(agent.system_prompt)} characters.")
    except Exception as e:
        print(f"[ERROR] AIAgent test failed: {e}")

if __name__ == "__main__":
    check_dependencies()
    is_ollama_up = check_ollama()
    test_ai_agent()
    
    if is_ollama_up:
        print("\nReady to run: python process_batch.py --use-llm")
    else:
        print("\nOllama is not running. You can still run process_batch.py without the --use-llm flag.")
