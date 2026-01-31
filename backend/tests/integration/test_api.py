
import pytest
import pytest_asyncio
from unittest.mock import patch
from httpx import AsyncClient, ASGITransport
from main import app

@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

@pytest.fixture
def mock_upload_file():
    """Create a mock video file for upload"""
    return {
        "file": ("test.mp4", b"fake video content", "video/mp4")
    }

@pytest.mark.asyncio
async def test_root_endpoint(client):
    """Test health check"""
    response = await client.get("/")
    assert response.status_code == 200
    assert "status" in response.json()

@pytest.mark.asyncio
async def test_upload_video(mock_upload_file, client):
    """Test video upload endpoint triggers background task"""
    # Patch the function imported in api/routes.py, not the original source
    with patch('api.routes.process_video') as mock_process:
        # Mock pipeline to avoid processing
        mock_process.return_value = None
        
        response = await client.post("/api/process/upload", files=mock_upload_file)
        
        assert response.status_code == 200
        assert response.json()["message"] == "Upload complete, processing started"
        assert "session_id" in response.json()

@pytest.mark.asyncio
async def test_process_url(client):
    """Test URL processing endpoint"""
    with patch('api.routes.process_video') as mock_process:
        payload = {"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}
        
        response = await client.post("/api/process/url", json=payload)
        
        assert response.status_code == 200
        assert "session_id" in response.json()
