
import pytest
from unittest.mock import patch, MagicMock
from services.transcription import transcribe_audio

@pytest.mark.asyncio
async def test_transcribe_video():
    """Test transcription service"""
    with patch('services.transcription.WhisperModel') as MockWhisper:
        # User input
        audio_path = "audio.wav"
        
        # Mock model
        mock_model = MockWhisper.return_value
        
        # Mock segments
        mock_segment = MagicMock()
        mock_segment.start = 0.0
        mock_segment.end = 10.0
        mock_segment.text = "Hello"
        
        mock_model.transcribe.return_value = ([mock_segment], None)
        
        # Run
        result = await transcribe_audio(audio_path)
        
        assert result is not None
        assert result[0][0] == "Hello"
        mock_model.transcribe.assert_called_once()
