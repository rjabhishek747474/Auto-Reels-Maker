
import asyncio
import os
import sys
from dotenv import load_dotenv

load_dotenv()
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.highlight_selector import select_highlights

# Mock data (10 mins of text)
MOCK_TRANSCRIPTION = """
0.00-10.00: Welcome to this video about starting a business. Today we will discuss the first steps.
10.00-20.00: First, you need an idea. A good idea solves a problem.
20.00-60.00: Let's talk about validation. You must validate your idea before building.
60.00-80.00: Ask potential customers if they would pay for it.
80.00-140.00: Next is the business plan. It doesn't have to be long. Just one page is enough. (This is a good segment).
140.00-200.00: Finance is crucial. Keep your costs low.
200.00-260.00: Marketing comes after product. Or does it? Maybe marketing comes first.
260.00-320.00: Building a team is hard. Hire slow, fire fast.
320.00-380.00: Sales cure all ills. If you have sales, you are alive.
380.00-440.00: scaling is the final step.
""" * 5 # Repeat to make it long enough

async def test_gemini():
    print("Testing select_highlights with MOCK data...")
    try:
        highlights = await select_highlights(MOCK_TRANSCRIPTION, on_progress=print)
        print(f"Result: {len(highlights)} highlights")
        for h in highlights:
            print(f"- {h.start}-{h.end}: {h.reason}")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    asyncio.run(test_gemini())
