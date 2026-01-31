
import asyncio
import os
import sys

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from backend.services.highlight_selector import select_highlight
from backend.core.config import settings

# Dummy transcription
DUMMY_TRANSCRIPTION = """
0.00 - 5.00: Welcome to this video about artificial intelligence.
5.00 - 10.00: AI is changing the world in many ways.
10.00 - 15.00: For example, it helps us write code faster.
15.00 - 60.00: [Long explanation about neural networks and how they work, discussing layers, weights, and biases...]
60.00 - 120.00: [More detailed explanation about transformers and attention mechanisms...]
120.00 - 130.00: In conclusion, AI is a powerful tool.
"""

async def test_gemini():
    print(f"Testing Gemini with key: {settings.google_api_key[:5]}...")
    print("Function: select_highlight")
    
    try:
        result = await select_highlight(
            transcription_text=DUMMY_TRANSCRIPTION,
            on_progress=lambda msg: print(f"Progress: {msg}")
        )
        
        if result:
            print("\nSUCCESS!")
            print(f"Selected: {result.start}s - {result.end}s")
            print(f"Score: {result.score}")
            print(f"Reason: {result.reason}")
        else:
            print("\nFAILED: No result returned (but no exception raised?)")
            
    except Exception as e:
        print(f"\nCRITICAL FAILURE: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if not settings.google_api_key:
        print("ERROR: GOOGLE_API_KEY not found in env")
    else:
        asyncio.run(test_gemini())
