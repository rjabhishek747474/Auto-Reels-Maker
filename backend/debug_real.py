
import asyncio
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.youtube_downloader import download_youtube_video
from services.transcription import transcribe_audio, format_transcription
from services.highlight_selector import select_highlights
from services.video_editor import crop_video_segment
from services.subtitles import add_subtitles_to_video

async def run_debug(url: str):
    print(f"DEBUG: Starting processing for {url}")
    
    # 1. Download
    print("DEBUG: Step 1 - Downloading...")
    # Check if exists (hacky check for debug)
    output_dir = "debug_output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    existing_files = [f for f in os.listdir(output_dir) if f.endswith(".mp4") and "reel" not in f]
    if existing_files:
        video_path = os.path.join(output_dir, existing_files[0])
        print(f"DEBUG: Using existing video: {video_path}")
    else:
        try:
            video_path, title = await download_youtube_video(url, output_dir=output_dir)
            print(f"DEBUG: Downloaded to {video_path}")
        except Exception as e:
            print(f"DEBUG: Download FAILED: {e}")
            return

    # 2. Transcribe
    print("DEBUG: Step 2 - Transcribing...")
    try:
        transcript = await transcribe_audio(video_path)
        formatted_transcript = format_transcription(transcript)
        print(f"DEBUG: Transcription complete. Length: {len(formatted_transcript)} chars")
    except Exception as e:
        print(f"DEBUG: Transcription FAILED: {e}")
        return

    # 3. Select Highlights (Gemini)
    print("DEBUG: Step 3 - Selecting Highlights (Gemini)...")
    try:
        # Pass print as on_progress to see internal errors
        highlights = await select_highlights(formatted_transcript, on_progress=print)
        print(f"DEBUG: Selected {len(highlights)} highlights")
        for i, h in enumerate(highlights):
            print(f"  #{i+1}: {h.start}s to {h.end}s: {h.reason[:50]}...")
    except Exception as e:
        print(f"DEBUG: Highlight Selection FAILED: {e}")
        return

    if not highlights:
        print("DEBUG: No highlights found. Stopping.")
        return

    # 4. Crop ALL highlights
    for i, h in enumerate(highlights):
        clip_num = i + 1
        print(f"\nDEBUG: Processing Reel {clip_num}...")
        try:
            output_path = f"debug_output/reel_{clip_num}.mp4"
            await crop_video_segment(video_path, output_path, h.start, h.end)
            print(f"DEBUG: Cropped to {output_path}")
        except Exception as e:
            print(f"DEBUG: Cropping FAILED: {e}")

    print("\nDEBUG: SUCCESS! Multiple reels (simulated) created.")

if __name__ == "__main__":
    # Use the user's video
    url = "https://youtu.be/bNMoysgfSIs?si=n6sJHb-EdQ5RYa3y" 
    asyncio.run(run_debug(url))
