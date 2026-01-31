
import pytest
from unittest.mock import patch, MagicMock
from services.youtube_downloader import download_youtube_video
from pytubefix.exceptions import VideoUnavailable

@pytest.mark.asyncio
async def test_download_video_success():
    """Test successful video download"""
    with patch('services.youtube_downloader.YouTube') as MockYouTube:
        # User entered URL
        url = "https://www.youtube.com/watch?v=123"
        output_dir = "test_output"
        
        # Setup mock
        mock_yt_instance = MockYouTube.return_value
        mock_yt_instance.check_availability.return_value = None
        mock_yt_instance.title = "Test Video"
        
        # Mock streams
        mock_stream = MagicMock()
        mock_stream.resolution = "1080p"
        mock_stream.download.return_value = "test_output/video.mp4"
        mock_stream.filesize = 10485760 # 10MB
        mock_stream.is_progressive = True
        
        # Mock query chain
        mock_query = MagicMock()
        mock_query.order_by.return_value.desc.return_value = [mock_stream]
        mock_yt_instance.streams.filter.return_value = mock_query
        
        # Run function
        result = await download_youtube_video(url, output_dir)
        
        assert result == ("test_output/video.mp4", "Test Video")
        mock_stream.download.assert_called_once()

@pytest.mark.asyncio
async def test_download_video_failure():
    """Test download failure (e.g. video unavailable)"""
    with patch('services.youtube_downloader.YouTube') as MockYouTube:
        mock_yt_instance = MockYouTube.return_value
        mock_yt_instance.check_availability.side_effect = VideoUnavailable("Video not found")
        
        with pytest.raises(Exception): # The service wraps errors
            await download_youtube_video("https://bad.url", "out")
