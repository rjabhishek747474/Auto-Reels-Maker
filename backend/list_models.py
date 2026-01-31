
import os
import sys
from dotenv import load_dotenv
from google import genai

load_dotenv()

def list_models():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("No API Key")
        return

    client = genai.Client(api_key=api_key)
    try:
        print("Listing models...")
        # Note: new SDK might use different method for listing
        # trying client.models.list()
        for m in client.models.list():
            print(f"- {m.name} (display: {m.display_name})")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    list_models()
