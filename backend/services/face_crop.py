"""
Face detection and vertical cropping service
Adapted from AI-Youtube-Shorts-Generator/Components/FaceCrop.py
"""
import asyncio
import os
from typing import Optional, Tuple
import cv2
import numpy as np
from moviepy import VideoFileClip

from core.config import settings


async def crop_to_vertical(
    input_path: str,
    output_path: str,
    on_progress: Optional[callable] = None
) -> str:
    """
    Crop video to vertical 9:16 format with smart face detection.
    
    - Face videos: Static face-centered crop (no jerky movement)
    - Screen recordings: Half-width display with motion tracking
    
    Args:
        input_path: Path to input video
        output_path: Path for output vertical video
        on_progress: Callback for progress updates
        
    Returns:
        Path to cropped video
    """
    
    def _crop():
        # Load face cascade classifier
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
        cap = cv2.VideoCapture(input_path, cv2.CAP_FFMPEG)
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {input_path}")
        
        # Get video properties
        original_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        original_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Calculate vertical dimensions (9:16 aspect ratio)
        vertical_height = original_height
        vertical_width = int(vertical_height * 9 / 16)
        
        if on_progress:
            on_progress(f"Input: {original_width}x{original_height} → Output: {vertical_width}x{vertical_height}")
        
        if original_width < vertical_width:
            raise ValueError(f"Video width ({original_width}) too narrow for 9:16 crop")
        
        # Detect face position in first 30 frames
        if on_progress:
            on_progress("Detecting faces for crop positioning...")
        
        face_positions = []
        for i in range(min(30, total_frames)):
            ret, frame = cap.read()
            if not ret:
                break
            
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=8,
                minSize=(30, 30)
            )
            
            if len(faces) > 0:
                # Get largest face
                best_face = max(faces, key=lambda f: f[2] * f[3])
                x, y, w, h = best_face
                face_center_x = x + w // 2
                face_positions.append(face_center_x)
        
        # Determine crop strategy
        if face_positions:
            # Face detected - use static center crop
            avg_face_x = int(sorted(face_positions)[len(face_positions) // 2])
            avg_face_x += 60  # Slight offset to prevent right-side cutoff
            x_start = max(0, min(avg_face_x - vertical_width // 2, original_width - vertical_width))
            use_motion_tracking = False
            
            if on_progress:
                on_progress(f"✓ Face detected. Using face-centered crop at x={x_start}")
        else:
            # No face - use motion tracking for screen recordings
            use_motion_tracking = True
            x_start = 0
            
            if on_progress:
                on_progress("✗ No face detected. Using motion tracking for screen recording")
        
        # Reset video to beginning
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        
        # Set up output
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (vertical_width, vertical_height))
        
        frame_count = 0
        smoothed_x = 0
        prev_gray = None
        update_interval = int(fps)  # Update once per second
        
        # For motion tracking with scaled frame
        if use_motion_tracking:
            target_display_width = original_width * 0.67
            scale = vertical_width / target_display_width
            scaled_width = int(original_width * scale)
            scaled_height = int(original_height * scale)
            
            if scaled_height > vertical_height:
                scale = vertical_height / original_height
                scaled_width = int(original_width * scale)
                scaled_height = int(original_height * scale)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if use_motion_tracking:
                # Resize frame
                resized_frame = cv2.resize(
                    frame, (scaled_width, scaled_height),
                    interpolation=cv2.INTER_LANCZOS4
                )
                
                # Update motion tracking once per second
                if frame_count % update_interval == 0:
                    curr_gray = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2GRAY)
                    
                    if prev_gray is not None:
                        # Calculate optical flow
                        flow = cv2.calcOpticalFlowFarneback(
                            prev_gray, curr_gray, None,
                            0.5, 3, 15, 3, 5, 1.2, 0
                        )
                        magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)
                        
                        # Focus on significant motion
                        motion_threshold = 2.0
                        significant_motion = magnitude > motion_threshold
                        
                        if np.any(significant_motion):
                            col_motion = np.sum(magnitude * significant_motion, axis=0)
                            
                            if np.sum(col_motion) > 0:
                                motion_x = int(np.average(
                                    np.arange(scaled_width),
                                    weights=col_motion
                                ))
                                target_x = max(0, min(
                                    motion_x - vertical_width // 2,
                                    scaled_width - vertical_width
                                ))
                                # Smooth tracking (90% previous, 10% new)
                                smoothed_x = int(0.90 * smoothed_x + 0.10 * target_x)
                    
                    prev_gray = curr_gray
                
                # Crop from scaled frame
                crop_x_start = int(smoothed_x)
                crop_x_end = min(crop_x_start + vertical_width, scaled_width)
                
                if crop_x_end - crop_x_start < vertical_width:
                    crop_x_start = max(0, crop_x_end - vertical_width)
                
                cropped_frame = resized_frame[:, crop_x_start:crop_x_end]
                
                # Add letterboxing if needed
                if scaled_height < vertical_height:
                    canvas = np.zeros((vertical_height, vertical_width, 3), dtype=np.uint8)
                    offset_y = (vertical_height - scaled_height) // 2
                    canvas[offset_y:offset_y+scaled_height, :] = cropped_frame
                    cropped_frame = canvas
                elif scaled_height > vertical_height:
                    cropped_frame = cropped_frame[:vertical_height, :]
            else:
                # Face-detected: static crop
                cropped_frame = frame[:, x_start:x_start+vertical_width]
            
            out.write(cropped_frame)
            frame_count += 1
            
            if frame_count % 100 == 0 and on_progress:
                on_progress(f"Cropping: {frame_count}/{total_frames} frames")
        
        cap.release()
        out.release()
        
        if on_progress:
            on_progress(f"✓ Vertical crop complete: {output_path}")
        
        return output_path
    
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _crop)


async def combine_video_audio(
    video_path: str,
    audio_source_path: str,
    output_path: str,
    fps: Optional[float] = None,
    on_progress: Optional[callable] = None
) -> str:
    """
    Combine a video with audio from another source.
    
    Args:
        video_path: Path to video (without or with wrong audio)
        audio_source_path: Path to video/audio with correct audio
        output_path: Path for final output
        fps: Frame rate (default: from video)
        on_progress: Callback for progress updates
        
    Returns:
        Path to combined video
    """
    
    def _combine():
        if on_progress:
            on_progress("Combining video with audio...")
        
        clip_with_audio = VideoFileClip(audio_source_path)
        clip_without_audio = VideoFileClip(video_path)
        
        audio = clip_with_audio.audio
        combined = clip_without_audio.set_audio(audio)
        
        actual_fps = fps or clip_without_audio.fps
        
        combined.write_videofile(
            output_path,
            codec='libx264',
            audio_codec='aac',
            fps=actual_fps,
            preset='medium',
            bitrate='3000k',
            verbose=False,
            logger=None
        )
        
        clip_with_audio.close()
        clip_without_audio.close()
        combined.close()
        
        if on_progress:
            on_progress(f"✓ Final video saved: {output_path}")
        
        return output_path
    
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _combine)
