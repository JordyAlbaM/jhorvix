import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

# Load .env
dotenv_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=dotenv_path)

from core.api_clients import DeepSeekAgent

def test():
    agent = DeepSeekAgent(user_name="ingeniero", humor_level=5)
    
    print("--- Test 1: Ask for Word document ---")
    gen = agent.generate("Escribe un documento en Word que explique los beneficios de la inteligencia artificial y guárdalo como beneficios_ia.docx")
    for chunk in gen:
        print(chunk, end="", flush=True)
    print("\n")
    
    print("--- Test 2: Conversational consistency (follow up) ---")
    gen2 = agent.generate("¿Qué guardaste en ese archivo? Resúmelo en una oración.")
    for chunk in gen2:
        print(chunk, end="", flush=True)
    print("\n")

if __name__ == "__main__":
    test()
