"""
Video editing service for audio extraction and clip cropping
Adapted from AI-Youtube-Shorts-Generator/Components/Edit.py
"""
import asyncio
import os
from typing import Optional
from moviepy import VideoFileClip

from core.config import settings


async def extract_audio(
    video_path: str,
    output_path: Optional[str] = None,
    on_progress: Optional[callable] = None
) -> str:
    """
    Extract audio from video file.
    
    Args:
        video_path: Path to input video
        output_path: Path for output audio (default: auto-generated .wav)
        on_progress: Callback for progress updates
        
    Returns:
        Path to extracted audio file
    """
    
    def _extract():
        if output_path is None:
            base = os.path.splitext(video_path)[0]
            audio_path = f"{base}_audio.wav"
        else:
            audio_path = output_path
        
        if on_progress:
            on_progress(f"Extracting audio from video...")
        
        video_clip = VideoFileClip(video_path)
        video_clip.audio.write_audiofile(
            audio_path,
            fps=16000,  # Whisper expects 16kHz
            nbytes=2,
            codec='pcm_s16le'
        )
        video_clip.close()
        
        if on_progress:
            on_progress(f"Audio extracted: {audio_path}")
        
        return audio_path
    
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _extract)


async def crop_video_segment(
    input_path: str,
    output_path: str,
    start_time: float,
    end_time: float,
    on_progress: Optional[callable] = None
) -> str:
    """
    Crop a segment from a video file.
    
    Args:
        input_path: Path to input video
        output_path: Path for output clip
        start_time: Start time in seconds
        end_time: End time in seconds
        on_progress: Callback for progress updates
        
    Returns:
        Path to cropped video
    """
    
    def _crop():
        if on_progress:
            on_progress(f"Cropping video: {start_time:.1f}s - {end_time:.1f}s")
        
        with VideoFileClip(input_path) as video:
            # Ensure end_time doesn't exceed video duration
            max_time = video.duration - 0.1
            actual_end = min(end_time, max_time)
            
            if actual_end != end_time and on_progress:
                on_progress(f"Adjusted end time to {actual_end:.1f}s (video duration: {video.duration:.1f}s)")
            
            # Create subclip
            cropped = video.subclip(start_time, actual_end)
            
            # Write output
            cropped.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac'
            )
        
        if on_progress:
            on_progress(f"Video segment extracted: {output_path}")
        
        return output_path
    
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _crop)


def get_video_info(video_path: str) -> dict:
    """
    Get video metadata.
    
    Args:
        video_path: Path to video file
        
    Returns:
        Dict with video info (duration, width, height, fps)
    """
    with VideoFileClip(video_path) as video:
        return {
            "duration": video.duration,
            "width": video.w,
            "height": video.h,
            "fps": video.fps,
            "size_mb": os.path.getsize(video_path) / (1024 * 1024)
        }
