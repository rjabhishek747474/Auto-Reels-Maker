
import pytest
from unittest.mock import patch, MagicMock
from services.highlight_selector import select_highlight
from google.genai.errors import ClientError

@pytest.mark.asyncio
async def test_select_highlight_success(mock_gemini_response, mock_transcription):
    """Test successful highlight selection"""
    with patch('google.genai.Client') as MockClient:
        # Setup mock client
        mock_instance = MockClient.return_value
        mock_instance.models.generate_content.return_value = mock_gemini_response
        
        result = await select_highlight(mock_transcription)
        
        assert result is not None
        assert result.start == 10.0
        assert result.end == 70.0
        assert result.score == 0.9

@pytest.mark.asyncio
async def test_select_highlight_retry_on_429(mock_transcription, mock_gemini_response):
    """Test retry logic on rate limit"""
    with patch('google.genai.Client') as MockClient:
        mock_instance = MockClient.return_value
        
        # Mock 429 error then success
        error_429 = ClientError(code=429, response_json={"error": {"message": "Rate limit"}}, response=None)
        mock_instance.models.generate_content.side_effect = [error_429, mock_gemini_response]
        
        # Mock time.sleep to speed up test
        with patch('time.sleep') as mock_sleep:
            result = await select_highlight(mock_transcription)
            
            assert result is not None
            assert mock_instance.models.generate_content.call_count == 2
            mock_sleep.assert_called_once()

@pytest.mark.asyncio
async def test_select_highlight_fallback_model(mock_transcription, mock_gemini_response):
    """Test fallback to secondary model if first fails with non-retryable error"""
    with patch('google.genai.Client') as MockClient:
        mock_instance = MockClient.return_value
        
        # First model fails with generic error (not 429)
        error_generic = Exception("Generic Error")
        # Second model succeeds
        mock_instance.models.generate_content.side_effect = [error_generic, mock_gemini_response]
        
        result = await select_highlight(mock_transcription)
        
        assert result is not None
        assert mock_instance.models.generate_content.call_count == 2
        
        # Verify calls were made with different models
        calls = mock_instance.models.generate_content.call_args_list
        assert calls[0].kwargs['model'] == 'gemini-1.5-flash'
        assert calls[1].kwargs['model'] == 'gemini-2.0-flash'

@pytest.mark.asyncio
async def test_select_highlight_all_fail(mock_transcription):
    """Test failure when all models fail"""
    with patch('google.genai.Client') as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.models.generate_content.side_effect = Exception("All Failed")
        
        result = await select_highlight(mock_transcription)
        
        assert result is None
