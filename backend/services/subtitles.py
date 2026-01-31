"""
Subtitle rendering service with stylized captions
Adapted from AI-Youtube-Shorts-Generator/Components/Subtitles.py
"""
import asyncio
import os
from typing import List, Tuple, Optional
from moviepy import VideoFileClip, TextClip, CompositeVideoClip

from core.config import settings


# Subtitle styling configuration
SUBTITLE_CONFIG = {
    "font": "Franklin-Gothic",  # Fallback: Arial-Bold, Impact
    "color": "#2699ff",  # Blue text
    "stroke_color": "black",
    "stroke_width": 2,
    "fontsize_ratio": 0.065,  # 6.5% of video height
    "margin_bottom": 100,  # Pixels from bottom
    "margin_sides": 50,  # Pixels from each side
}


async def add_subtitles_to_video(
    input_video: str,
    output_video: str,
    transcriptions: List[Tuple[str, float, float]],
    video_start_time: float = 0,
    on_progress: Optional[callable] = None
) -> str:
    """
    Burn stylized subtitles into video.
    
    Args:
        input_video: Path to input video
        output_video: Path for output video with subtitles
        transcriptions: List of (text, start, end) from transcription
        video_start_time: Offset if video was cropped (to adjust timestamps)
        on_progress: Callback for progress updates
        
    Returns:
        Path to video with burned-in subtitles
    """
    
    def _add_subtitles():
        if on_progress:
            on_progress("Loading video for subtitle rendering...")
        
        video = VideoFileClip(input_video)
        video_duration = video.duration
        
        # Filter transcriptions to only those within the video timeframe
        relevant_transcriptions = []
        for text, start, end in transcriptions:
            # Adjust times relative to video start
            adjusted_start = start - video_start_time
            adjusted_end = end - video_start_time
            
            # Only include if within video duration
            if adjusted_end > 0 and adjusted_start < video_duration:
                adjusted_start = max(0, adjusted_start)
                adjusted_end = min(video_duration, adjusted_end)
                relevant_transcriptions.append([text.strip(), adjusted_start, adjusted_end])
        
        if not relevant_transcriptions:
            if on_progress:
                on_progress("No transcriptions found for this segment, copying video...")
            video.write_videofile(
                output_video,
                codec='libx264',
                audio_codec='aac'
            )
            video.close()
            return output_video
        
        if on_progress:
            on_progress(f"Adding {len(relevant_transcriptions)} subtitle segments...")
        
        # Calculate dynamic font size based on video height
        dynamic_fontsize = int(video.h * SUBTITLE_CONFIG["fontsize_ratio"])
        
        # Create text clips for each segment
        text_clips = []
        
        for text, start, end in relevant_transcriptions:
            text = text.strip()
            if not text:
                continue
            
            # Try different fonts if Franklin Gothic not available
            fonts_to_try = [
                SUBTITLE_CONFIG["font"],
                "Arial-Bold",
                "Impact",
                "DejaVu-Sans-Bold"
            ]
            
            txt_clip = None
            for font in fonts_to_try:
                try:
                    txt_clip = TextClip(
                        text,
                        fontsize=dynamic_fontsize,
                        color=SUBTITLE_CONFIG["color"],
                        stroke_color=SUBTITLE_CONFIG["stroke_color"],
                        stroke_width=SUBTITLE_CONFIG["stroke_width"],
                        font=font,
                        method='caption',
                        size=(video.w - SUBTITLE_CONFIG["margin_sides"] * 2, None)
                    )
                    break
                except Exception:
                    continue
            
            if txt_clip is None:
                # Fallback without specific font
                txt_clip = TextClip(
                    text,
                    fontsize=dynamic_fontsize,
                    color=SUBTITLE_CONFIG["color"],
                    stroke_color=SUBTITLE_CONFIG["stroke_color"],
                    stroke_width=SUBTITLE_CONFIG["stroke_width"],
                    method='caption',
                    size=(video.w - SUBTITLE_CONFIG["margin_sides"] * 2, None)
                )
            
            # Position at bottom center
            txt_clip = txt_clip.set_position((
                'center',
                video.h - txt_clip.h - SUBTITLE_CONFIG["margin_bottom"]
            ))
            txt_clip = txt_clip.set_start(start)
            txt_clip = txt_clip.set_duration(end - start)
            
            text_clips.append(txt_clip)
        
        if on_progress:
            on_progress(f"Rendering {len(text_clips)} subtitle clips...")
        
        # Composite video with subtitles
        final_video = CompositeVideoClip([video] + text_clips)
        
        # Write output
        final_video.write_videofile(
            output_video,
            codec='libx264',
            audio_codec='aac',
            fps=video.fps,
            preset='medium',
            bitrate='3000k'
        )
        
        video.close()
        final_video.close()
        
        if on_progress:
            on_progress(f"✓ Subtitles burned in: {output_video}")
        
        return output_video
    
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _add_subtitles)


def get_word_level_subtitles(
    transcriptions: List[Tuple[str, float, float]],
    words_per_segment: int = 5
) -> List[Tuple[str, float, float]]:
    """
    Break down transcriptions into smaller word-level segments for
    more dynamic subtitle display.
    
    Args:
        transcriptions: Original transcription segments
        words_per_segment: Max words per subtitle
        
    Returns:
        List of smaller subtitle segments
    """
    word_segments = []
    
    for text, start, end in transcriptions:
        words = text.strip().split()
        if not words:
            continue
        
        duration = end - start
        time_per_word = duration / len(words)
        
        # Group words
        for i in range(0, len(words), words_per_segment):
            group = words[i:i + words_per_segment]
            group_start = start + (i * time_per_word)
            group_end = min(start + ((i + len(group)) * time_per_word), end)
            word_segments.append((" ".join(group), group_start, group_end))
    
    return word_segments
