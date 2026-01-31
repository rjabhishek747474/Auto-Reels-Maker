
import pytest
import asyncio
from unittest.mock import MagicMock
from typing import Generator

@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_gemini_response():
    """Returns a mock Gemini API response object"""
    mock_response = MagicMock()
    mock_response.text = '{"start": 10.0, "end": 70.0, "score": 0.9, "reason": "Good clip", "content": "Text"}'
    return mock_response

@pytest.fixture
def mock_transcription():
    """Returns a dummy transcription text"""
    return "0.00-10.00: Intro\n10.00-70.00: Main content\n70.00-80.00: Outro"
