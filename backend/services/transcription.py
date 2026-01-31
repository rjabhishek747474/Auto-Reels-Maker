"""
Audio transcription service using Whisper
Adapted from AI-Youtube-Shorts-Generator/Components/Transcription.py
"""
import asyncio
from typing import List, Tuple, Optional
import torch
from faster_whisper import WhisperModel

from core.config import settings


# Cache the model to avoid reloading
_model_cache: Optional[WhisperModel] = None


def get_device() -> str:
    """Get the best available device for inference"""
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def get_whisper_model() -> WhisperModel:
    """Get or create the Whisper model (cached)"""
    global _model_cache
    
    if _model_cache is None:
        device = get_device()
        print(f"Loading Whisper model '{settings.whisper_model}' on {device}")
        _model_cache = WhisperModel(
            settings.whisper_model,
            device=device,
            compute_type="float16" if device == "cuda" else "float32"
        )
        print("Whisper model loaded successfully")
    
    return _model_cache


async def transcribe_audio(
    audio_path: str,
    language: str = "en",
    on_progress: Optional[callable] = None
) -> List[Tuple[str, float, float]]:
    """
    Transcribe audio file using Whisper.
    
    Args:
        audio_path: Path to audio file (WAV, MP3, etc.)
        language: Language code (default: "en")
        on_progress: Callback function for progress updates
        
    Returns:
        List of tuples: (text, start_time, end_time)
    """
    
    def _transcribe():
        if on_progress:
            on_progress("Loading Whisper model...")
        
        model = get_whisper_model()
        device = get_device()
        
        if on_progress:
            on_progress(f"Transcribing audio on {device.upper()}...")
        
        segments, info = model.transcribe(
            audio=audio_path,
            beam_size=5,
            language=language,
            max_new_tokens=128,
            condition_on_previous_text=False,
            word_timestamps=True  # Enable word-level timestamps
        )
        
        # Convert generator to list
        segments = list(segments)
        
        # Extract text and timestamps
        extracted = [
            (segment.text.strip(), segment.start, segment.end)
            for segment in segments
            if segment.text.strip()
        ]
        
        if on_progress:
            on_progress(f"Transcription complete: {len(extracted)} segments")
        
        return extracted
    
    # Run in thread pool to avoid blocking
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _transcribe)


def format_transcription(transcriptions: List[Tuple[str, float, float]]) -> str:
    """
    Format transcriptions as timestamped text for LLM processing.
    
    Args:
        transcriptions: List of (text, start, end) tuples
        
    Returns:
        Formatted string with timestamps
    """
    lines = []
    for text, start, end in transcriptions:
        lines.append(f"{start:.2f} - {end:.2f}: {text}")
    return "\n".join(lines)


def get_gpu_status() -> dict:
    """Get GPU availability status"""
    cuda_available = torch.cuda.is_available()
    
    status = {
        "cuda_available": cuda_available,
        "device": "cuda" if cuda_available else "cpu",
        "device_name": None,
        "memory_total_gb": None,
        "memory_free_gb": None
    }
    
    if cuda_available:
        status["device_name"] = torch.cuda.get_device_name(0)
        memory_total = torch.cuda.get_device_properties(0).total_memory
        memory_free = torch.cuda.memory_reserved(0) - torch.cuda.memory_allocated(0)
        status["memory_total_gb"] = round(memory_total / (1024**3), 2)
        status["memory_free_gb"] = round(memory_free / (1024**3), 2)
    
    return status
