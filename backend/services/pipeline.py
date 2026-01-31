"""
Main pipeline orchestrator for video processing
Coordinates all services into a complete workflow
"""
import asyncio
import os
import re
import zipfile
from typing import Optional, Callable, List
from slugify import slugify

from core.config import settings, ensure_directories
from core.session import (
    session_manager, SessionData, SessionStatus, HighlightSegment
)
from services.youtube_downloader import download_youtube_video
from services.video_editor import extract_audio, crop_video_segment, get_video_info
from services.transcription import transcribe_audio, format_transcription
from services.highlight_selector import select_highlights, regenerate_highlight
from services.face_crop import crop_to_vertical, combine_video_audio
from services.subtitles import add_subtitles_to_video


def clean_filename(title: str, max_length: int = 80) -> str:
    """Generate clean, slugified filename"""
    cleaned = slugify(title, max_length=max_length, lowercase=True)
    return cleaned or "output"


def is_youtube_url(input_str: str) -> bool:
    """Check if input is a YouTube URL"""
    youtube_patterns = [
        r'(youtube\.com/watch\?v=)',
        r'(youtu\.be/)',
        r'(youtube\.com/embed/)',
        r'(youtube\.com/v/)'
    ]
    return any(re.search(pattern, input_str) for pattern in youtube_patterns)


async def process_video(
    session_id: str,
    input_source: str,
    auto_approve: bool = False,
    on_progress: Optional[Callable[[str], None]] = None,
    on_approval_needed: Optional[Callable[[HighlightSegment], bool]] = None
) -> Optional[str]:
    """
    Main pipeline: Process video from input to final reel(s).
    
    Args:
        session_id: Unique session identifier
        input_source: YouTube URL or local file path
        auto_approve: Auto-approve highlights without waiting
        on_progress: Callback for progress updates (logs)
        on_approval_needed: Callback when highlight needs approval (returns True to approve)
        
    Returns:
        Path to final output video (or zip of videos), or None on failure
    """
    ensure_directories()
    session = session_manager.get_session(session_id)
    
    def log(message: str):
        """Log message and update session"""
        if on_progress:
            on_progress(message)
        session_manager.update_session(session_id, message=message)
    
    try:
        # ========================================
        # Step 1: Download or locate video
        # ========================================
        session_manager.update_session(
            session_id,
            status=SessionStatus.DOWNLOADING,
            progress=5
        )
        
        if is_youtube_url(input_source):
            log(f"Downloading from YouTube: {input_source}")
            session_manager.update_session(session_id, input_type="url")
            
            video_path, video_title = await download_youtube_video(
                input_source,
                output_dir=settings.upload_dir,
                on_progress=log
            )
        elif os.path.isfile(input_source):
            log(f"Using local file: {input_source}")
            session_manager.update_session(session_id, input_type="file")
            
            video_path = input_source
            video_title = os.path.splitext(os.path.basename(input_source))[0]
        else:
            raise ValueError(f"Invalid input: {input_source}")
        
        session_manager.update_session(
            session_id,
            video_path=video_path,
            video_title=video_title,
            progress=15
        )
        
        # Get video info
        info = get_video_info(video_path)
        log(f"Video loaded: {info['width']}x{info['height']}, {info['duration']:.1f}s, {info['size_mb']:.1f}MB")
        
        # ========================================
        # Step 2: Extract audio
        # ========================================
        session_manager.update_session(
            session_id,
            status=SessionStatus.EXTRACTING_AUDIO,
            progress=20
        )
        
        audio_path = os.path.join(
            settings.temp_dir,
            f"audio_{session_id}.wav"
        )
        audio_path = await extract_audio(video_path, audio_path, on_progress=log)
        session_manager.update_session(session_id, audio_path=audio_path)
        
        # ========================================
        # Step 3: Transcribe audio
        # ========================================
        session_manager.update_session(
            session_id,
            status=SessionStatus.TRANSCRIBING,
            progress=30
        )
        
        transcriptions = await transcribe_audio(audio_path, on_progress=log)
        
        if not transcriptions:
            raise ValueError("No transcriptions found in video")
        
        log(f"Transcribed {len(transcriptions)} segments")
        transcript_text = format_transcription(transcriptions)
        
        # ========================================
        # Step 4: AI Highlight Selection (Multiple)
        # ========================================
        session_manager.update_session(
            session_id,
            status=SessionStatus.SELECTING_HIGHLIGHTS,
            progress=40
        )
        
        highlights = await select_highlights(transcript_text, on_progress=log)
        
        if not highlights:
            raise ValueError("Failed to select highlight segments")
        
        session_manager.update_session(
            session_id,
            highlights=highlights
        )
        
        final_outputs = []
        
        # Loop through each highlight
        total_highlights = len(highlights)
        for i, highlight in enumerate(highlights):
            clip_num = i + 1
            log(f"Processing Highlight {clip_num}/{total_highlights}")
            
            session_manager.update_session(
                session_id,
                selected_highlight=highlight
            )
            
            # ========================================
            # Step 5: Approval (Sequential)
            # ========================================
            approved = auto_approve
            previous_highlights = [highlight]
            
            while not approved:
                session_manager.update_session(
                    session_id,
                    status=SessionStatus.AWAITING_APPROVAL,
                    progress=50 + int((i / total_highlights) * 5) # Micro-progress
                )
                
                log(f"Reel {clip_num}/{total_highlights}: Wait for approval ({highlight.start:.0f}s-{highlight.end:.0f}s)")
                log(f"Reason: {highlight.reason}")
                
                if on_approval_needed:
                    result = on_approval_needed(highlight)
                    if result == "approve" or result is True:
                        approved = True
                        log(f"Highlight {clip_num} approved")
                    elif result == "regenerate":
                        log("Regenerating highlight...")
                        highlight = await regenerate_highlight(
                            transcript_text,
                            previous_highlights,
                            on_progress=log
                        )
                        if highlight:
                            previous_highlights.append(highlight)
                            session_manager.update_session(
                                session_id,
                                selected_highlight=highlight
                            )
                        else:
                            log("Regeneration failed, keeping original")
                            approved = True # Proceed with original if regen fails? Or Retry loop? Keeping logic simple.
                    else:
                        # Skip this highlight
                        log(f"Highlight {clip_num} skipped/cancelled")
                        approved = False # Determine loop break?
                        break # Break inner while, proceed to next highlight?
                else:
                    log(f"Auto-approving in {settings.auto_approve_timeout}s...")
                    await asyncio.sleep(settings.auto_approve_timeout)
                    approved = True
                    log("Auto-approved")
            
            if not approved:
                continue # Skip processing this reel, go to next
            
            # ========================================
            # Step 6-9: Processing
            # ========================================
            try:
                session_manager.update_session(
                    session_id,
                    status=SessionStatus.CROPPING,
                    progress=60 + int((i / total_highlights) * 30),
                    message=f"Processing Reel {clip_num}..."
                )
                
                # Crop Segment
                temp_clip = os.path.join(settings.temp_dir, f"clip_{session_id}_{clip_num}.mp4")
                temp_clip = await crop_video_segment(video_path, temp_clip, highlight.start, highlight.end, on_progress=log)
                
                # Crop Vertical
                temp_cropped = os.path.join(settings.temp_dir, f"cropped_{session_id}_{clip_num}.mp4")
                temp_cropped = await crop_to_vertical(temp_clip, temp_cropped, on_progress=log)
                
                # Subtitles
                session_manager.update_session(session_id, status=SessionStatus.ADDING_SUBTITLES)
                temp_subtitled = os.path.join(settings.temp_dir, f"subtitled_{session_id}_{clip_num}.mp4")
                temp_subtitled = await add_subtitles_to_video(
                    temp_cropped, temp_subtitled, transcriptions, video_start_time=highlight.start, on_progress=log
                )
                
                # Finalize
                session_manager.update_session(session_id, status=SessionStatus.FINALIZING)
                clean_title = clean_filename(video_title)
                final_output = os.path.join(
                    settings.output_dir,
                    f"{clean_title}_{session_id}_reel{clip_num}.mp4"
                )
                
                final_output = await combine_video_audio(
                    temp_subtitled, temp_clip, final_output, on_progress=log
                )
                
                final_outputs.append(final_output)
                log(f"✓ Reel {clip_num} ready: {os.path.basename(final_output)}")
                
                # Immediate cleanup for this reel
                for f in [temp_clip, temp_cropped, temp_subtitled]:
                    if os.path.exists(f): 
                        os.remove(f)

            except Exception as e:
                log(f"Error processing reel {clip_num}: {e}")
                # Continue to next reel even if one fails
                continue
        
        # Cleanup audio
        if os.path.exists(audio_path):
            os.remove(audio_path)
            
        if not final_outputs:
            raise ValueError("No reels were generated (all skipped or failed)")
            
        # ========================================
        # Step 10: Zip Results if > 1
        # ========================================
        if len(final_outputs) > 1:
            log("Bundling multiple reels into ZIP...")
            clean_title = clean_filename(video_title)
            zip_path = os.path.join(settings.output_dir, f"{clean_title}_{session_id}_reels.zip")
            
            with zipfile.ZipFile(zip_path, 'w') as zipf:
                for file_path in final_outputs:
                    zipf.write(file_path, os.path.basename(file_path))
                    # Optionally remove individual files to save space? 
                    # User might prefer individual files. I'll keep them but return ZIP.
            
            final_result_path = zip_path
        else:
            final_result_path = final_outputs[0]
            
        session_manager.update_session(
            session_id,
            status=SessionStatus.COMPLETED,
            progress=100,
            output_path=final_result_path
        )
        
        log(f"✓ ALL PROCESSES COMPLETE. Output: {final_result_path}")
        return final_result_path
        
    except Exception as e:
        log(f"ERROR: {str(e)}")
        session_manager.update_session(
            session_id,
            status=SessionStatus.FAILED,
            message=str(e)
        )
        raise
