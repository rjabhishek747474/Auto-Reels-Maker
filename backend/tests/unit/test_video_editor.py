
import pytest
from unittest.mock import patch, MagicMock
from services.video_editor import crop_video_segment

@pytest.mark.asyncio
async def test_crop_video_segment():
    """Test video cropping logic"""
    with patch('services.video_editor.VideoFileClip') as MockVideoFileClip:
        # User input
        input_path = "input.mp4"
        start = 10.0
        end = 20.0
        
        # Mock video object
        mock_video = MockVideoFileClip.return_value
        mock_video.__enter__.return_value = mock_video
        mock_video.duration = 100.0
        mock_video.subclip.return_value = mock_video # Return self for chaining
        
        # Run
        output = await crop_video_segment(input_path, "output.mp4", start, end)
        
        # Verify
        assert output is not None
        mock_video.subclip.assert_called_with(start, end)
        mock_video.write_videofile.assert_called_once()
