import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")
print(f"API Key read: ...{api_key[-8:] if api_key else 'None'}")

for url in ["https://api.deepseek.com", "https://api.deepseek.com/v1"]:
    print(f"\nTesting with base_url={url}")
    client = OpenAI(api_key=api_key, base_url=url)
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": "Hola, dime 'OK'"}],
            max_tokens=10
        )
        print("Success!")
        print("Reply:", response.choices[0].message.content)
    except Exception as e:
        print("Failed:", e)
