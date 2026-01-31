"""
YouTube video downloader service
Adapted from AI-Youtube-Shorts-Generator/Components/YoutubeDownloader.py
"""
import os
import asyncio
from typing import Optional, Tuple
from pytubefix import YouTube
import ffmpeg
from slugify import slugify

from core.config import settings


def get_video_size(stream) -> float:
    """Get video stream size in MB"""
    return stream.filesize / (1024 * 1024)


async def download_youtube_video(
    url: str,
    output_dir: Optional[str] = None,
    resolution: Optional[str] = None,
    on_progress: Optional[callable] = None
) -> Tuple[str, str]:
    """
    Download video from YouTube URL.
    
    Args:
        url: YouTube video URL
        output_dir: Directory to save video (default: settings.upload_dir)
        resolution: Preferred resolution (e.g., "1080p", "720p") or None for auto
        on_progress: Callback function for progress updates
        
    Returns:
        Tuple of (video_path, video_title)
    """
    output_dir = output_dir or settings.upload_dir
    os.makedirs(output_dir, exist_ok=True)
    
    def _download():
        yt = YouTube(url)
        video_title = yt.title
        clean_title = slugify(video_title, max_length=80)
        
        # Get available video streams, ordered by resolution
        video_streams = yt.streams.filter(type="video").order_by('resolution').desc()
        audio_stream = yt.streams.filter(only_audio=True).first()
        
        if on_progress:
            on_progress(f"Found {len(list(video_streams))} video streams")
        
        # Select video stream
        selected_stream = None
        if resolution:
            # Try to find requested resolution
            for stream in video_streams:
                if stream.resolution == resolution:
                    selected_stream = stream
                    break
        
        # Default to highest quality
        if selected_stream is None:
            selected_stream = video_streams[0]
        
        if on_progress:
            size = get_video_size(selected_stream)
            on_progress(f"Selected: {selected_stream.resolution}, Size: {size:.2f} MB")
        
        # Download video
        if on_progress:
            on_progress(f"Downloading video: {video_title}")
        
        video_file = selected_stream.download(
            output_path=output_dir,
            filename_prefix="video_"
        )
        
        # If adaptive stream, need to download and merge audio
        if not selected_stream.is_progressive:
            if on_progress:
                on_progress("Downloading audio...")
            
            audio_file = audio_stream.download(
                output_path=output_dir,
                filename_prefix="audio_"
            )
            
            if on_progress:
                on_progress("Merging video and audio...")
            
            output_file = os.path.join(output_dir, f"{clean_title}.mp4")
            
            # Use ffmpeg to merge
            stream = ffmpeg.input(video_file)
            audio = ffmpeg.input(audio_file)
            stream = ffmpeg.output(
                stream, audio, output_file,
                vcodec='libx264',
                acodec='aac',
                strict='experimental'
            )
            ffmpeg.run(stream, overwrite_output=True, quiet=True)
            
            # Cleanup temp files
            os.remove(video_file)
            os.remove(audio_file)
        else:
            output_file = video_file
        
        if on_progress:
            on_progress(f"Download complete: {output_file}")
        
        return output_file, video_title
    
    # Run in thread pool to avoid blocking
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _download)


def get_available_resolutions(url: str) -> list[dict]:
    """
    Get list of available resolutions for a YouTube video.
    
    Args:
        url: YouTube video URL
        
    Returns:
        List of dicts with resolution info
    """
    yt = YouTube(url)
    video_streams = yt.streams.filter(type="video").order_by('resolution').desc()
    
    resolutions = []
    for stream in video_streams[:5]:  # Top 5 options
        resolutions.append({
            "resolution": stream.resolution,
            "size_mb": get_video_size(stream),
            "type": "Progressive" if stream.is_progressive else "Adaptive"
        })
    
    return resolutions
