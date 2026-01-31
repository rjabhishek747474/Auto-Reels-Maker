"""
AI Highlight Selection Service using Google Gemini
Adapted from AI-Youtube-Shorts-Generator/Components/LanguageTasks.py
"""
import asyncio
import json
import time
from typing import Optional
from google import genai
from google.genai import types
from google.genai.errors import ClientError

from core.config import settings
from core.session import HighlightSegment


HIGHLIGHT_PROMPT = """
You are an expert video editor analyzing a transcription to find the most engaging segment for a short-form video clip (TikTok, YouTube Shorts, Instagram Reels).

## Task
Select **3 distinct 60-120 second segments** from the transcription that contain the most engaging content.

## Selection Criteria (Score each 0-1)
1. **Emotional Intensity**: Strong opinions, reactions, humor, or emotional moments
2. **Topic Completeness**: A complete thought or argument that stands alone
3. **Hook Potential**: Opens with something attention-grabbing
4. **Call-to-Action**: Contains a clear takeaway or conclusion
5. **Controversy/Surprise**: Unexpected statements or controversial takes

## Rules
- Each segment MUST be between 60-120 seconds
- Do NOT cut sentences in the middle
- The segments should form complete, coherent thoughts
- Segments must NOT overlap
- Return exactly 3 segments sorted by score (highest first)

## Input Transcription
{transcription}

## Required Output Format (JSON List)
[
    {{
        "start": <start time in seconds as number>,
        "end": <end time in seconds as number>,
        "score": <overall engagement score 0-1>,
        "reason": "<brief explanation of why this segment was chosen>",
        "content": "<the actual text content of the selected segment>"
    }},
    {{
        "start": ...,
        "end": ...,
        ...
    }}
]
"""


async def select_highlights(
    transcription_text: str,
    on_progress: Optional[callable] = None,
    temperature: float = 0.7
) -> list[HighlightSegment]:
    """
    Use Gemini to select the best highlight segments from transcription.
    
    Args:
        transcription_text: Formatted transcription with timestamps
        on_progress: Callback for progress updates
        temperature: Model temperature (higher = more creative)
        
    Returns:
        List[HighlightSegment] (empty if selection fails)
    """
    
    def _call_gemini():
        if not settings.google_api_key:
            if on_progress:
                on_progress("ERROR: Google API key not set")
            return []

        client = genai.Client(api_key=settings.google_api_key)
        
        if on_progress:
            on_progress("Analyzing transcription for highlights...")
        
        # Tries available models (2.0 is current default for this key)
        models_to_try = [
            'gemini-2.0-flash',
            'gemini-2.0-flash-001',
            'gemini-1.5-flash', # Fallback
        ]
        
        prompt = HIGHLIGHT_PROMPT.format(transcription=transcription_text)
        
        last_error = None
        
        for model_id in models_to_try:
            try:
                if on_progress:
                    on_progress(f"Trying model: {model_id}...")
                
                # Retry logic for 429/503
                max_retries = 5
                for attempt in range(max_retries):
                    try:
                        response = client.models.generate_content(
                            model=model_id,
                            contents=prompt,
                            config=types.GenerateContentConfig(
                                temperature=temperature,
                                max_output_tokens=2000
                            )
                        )
                        break # Success
                    except ClientError as e:
                        if e.code == 429: # Resource Exhausted
                            if attempt < max_retries - 1:
                                wait_time = (2 ** attempt * 2) + 5 # 7s, 9s, 13s, 21s, 37s
                                if on_progress:
                                    on_progress(f"Rate limited (429). Retrying in {wait_time}s...")
                                time.sleep(wait_time)
                                continue
                        # If 404 (Not Found) let it loop to next model in outer loop
                        if e.code == 404:
                            if on_progress:
                                on_progress(f"Model {model_id} not found/supported, skipping...")
                            raise e 
                        raise e
                
                if not response.text:
                    if on_progress:
                        on_progress(f"Empty response from {model_id}")
                    continue # Try next model
                
                # Parse JSON response
                text = response.text.strip()
                if text.startswith("```"):
                    # Remove first line if it's ```json or just ```
                    lines = text.splitlines()
                    if lines[0].startswith("```"):
                        lines = lines[1:]
                    if lines[-1].startswith("```"):
                        lines = lines[:-1]
                    text = "\n".join(lines)
                text = text.strip()
                
                data = json.loads(text)
                
                segments = []
                data_list = data if isinstance(data, list) else [data]
                
                for item in data_list:
                    try:
                        seg = HighlightSegment(
                            start=float(item["start"]),
                            end=float(item["end"]),
                            score=float(item.get("score", 0.5)),
                            reason=item.get("reason", ""),
                            content=item.get("content", "")
                        )
                        
                        # Validate
                        if seg.end <= seg.start:
                            if on_progress:
                                on_progress(f"Skipping invalid range {seg.start} - {seg.end}")
                            continue

                        duration = seg.end - seg.start
                        if duration < 30 or duration > 180:
                            if on_progress:
                                on_progress(f"WARNING: Segment duration {duration:.0f}s outside ideal range")
                        
                        segments.append(seg)
                    except (KeyError, ValueError) as e:
                        if on_progress:
                            on_progress(f"Skipping malformed segment: {e}")
                            continue

                if not segments:
                    if on_progress:
                        on_progress(f"No valid segments found in response from {model_id}")
                    continue
                
                if on_progress:
                    on_progress(f"Selected {len(segments)} segments")
                    for i, seg in enumerate(segments):
                        on_progress(f"  #{i+1}: {seg.start:.0f}s - {seg.end:.0f}s (Score: {seg.score:.2f})")
                
                return segments
                
            except json.JSONDecodeError as e:
                if on_progress:
                    on_progress(f"JSON Parse Error ({model_id}): {e}")
                last_error = e
                continue
            except ClientError as e:
                if on_progress:
                    on_progress(f"API Error ({model_id}): {e.message}")
                last_error = e
                continue
            except Exception as e:
                if on_progress:
                    on_progress(f"Error ({model_id}): {e}")
                last_error = e
                continue
        
        if on_progress and last_error:
            on_progress(f"All models failed. Last error: {last_error}")
        return []
    
    # Run in thread pool
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _call_gemini)

# Backward compatibility alias (returns first segment or None)
async def select_highlight(
    transcription_text: str,
    on_progress: Optional[callable] = None,
    temperature: float = 0.7
) -> Optional[HighlightSegment]:
    segments = await select_highlights(transcription_text, on_progress, temperature)
    return segments[0] if segments else None


async def regenerate_highlight(
    transcription_text: str,
    previous_segments: list[HighlightSegment],
    on_progress: Optional[callable] = None
) -> Optional[HighlightSegment]:
    """
    Regenerate highlight avoiding previously selected segments.
    
    Args:
        transcription_text: Formatted transcription
        previous_segments: List of previously selected segments to avoid
        on_progress: Callback for progress updates
        
    Returns:
        New HighlightSegment or None
    """
    # Add context about previous selections
    avoid_text = "\n\n## AVOID THESE SEGMENTS (already selected):\n"
    for seg in previous_segments:
        avoid_text += f"- {seg.start:.0f}s - {seg.end:.0f}s\n"
    
    modified_transcription = transcription_text + avoid_text
    
    return await select_highlight(
        modified_transcription,
        on_progress=on_progress,
        temperature=0.9  # Higher temperature for more variety
    )
