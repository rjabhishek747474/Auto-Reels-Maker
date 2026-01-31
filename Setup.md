# Setup Guide - Auto-Reels-Maker

This guide covers environment configuration, API key setup, and customization options.

---

## Table of Contents

1. [Environment Configuration](#environment-configuration)
2. [API Key Setup](#api-key-setup)
3. [Whisper Model Selection](#whisper-model-selection)
4. [Directory Configuration](#directory-configuration)
5. [Docker Configuration](#docker-configuration)
6. [Production Setup](#production-setup)
7. [Advanced Configuration](#advanced-configuration)

---

## Environment Configuration

### Creating Your Environment File

```bash
# Copy the example configuration
cp .env.example .env

# Edit with your preferred editor
# Windows: notepad .env
# Linux/macOS: nano .env
```

### Environment Variables Reference

```env
# ===========================================
# AUTO-REELS-MAKER CONFIGURATION
# ===========================================

# -------------------------------------------
# API Keys (REQUIRED)
# -------------------------------------------
GOOGLE_API_KEY=your_gemini_api_key_here

# -------------------------------------------
# Whisper Configuration
# -------------------------------------------
# Options: tiny.en, base.en, small.en, medium.en, large-v3
WHISPER_MODEL=base.en

# -------------------------------------------
# Directory Configuration
# -------------------------------------------
OUTPUT_DIR=./output
UPLOAD_DIR=./uploads
TEMP_DIR=./temp

# -------------------------------------------
# Logging Configuration
# -------------------------------------------
# Options: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL=INFO

# -------------------------------------------
# Server Configuration
# -------------------------------------------
HOST=0.0.0.0
PORT=8000
```

---

## API Key Setup

### Google Gemini API Key

The Gemini API is used for AI-powered highlight selection.

#### Step 1: Get Your API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the generated key

#### Step 2: Add to Environment

```env
GOOGLE_API_KEY=AIzaSy...your_key_here
```

#### Step 3: Verify the Key

```bash
# Test the API key
python -c "
import google.generativeai as genai
import os
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))
model = genai.GenerativeModel('gemini-1.5-flash')
response = model.generate_content('Say hello!')
print(response.text)
"
```

### API Key Security Best Practices

> ⚠️ **NEVER** commit your `.env` file to version control!

1. **Keep keys secret**: Never share or expose API keys
2. **Use environment variables**: Don't hardcode keys in source code
3. **Rotate keys regularly**: Regenerate keys periodically
4. **Monitor usage**: Check API dashboard for unusual activity
5. **Revoke if exposed**: Immediately regenerate if accidentally shared

---

## Whisper Model Selection

### Available Models

| Model | Size | Speed | Quality | VRAM Required | Best For |
|-------|------|-------|---------|---------------|----------|
| `tiny.en` | 39 MB | Fastest | Good | ~1 GB | Quick tests |
| `base.en` | 74 MB | Fast | Better | ~1 GB | **Recommended** |
| `small.en` | 244 MB | Medium | Great | ~2 GB | Better accuracy |
| `medium.en` | 769 MB | Slow | Excellent | ~5 GB | High accuracy |
| `large-v3` | 1.5 GB | Slowest | Best | ~10 GB | Maximum quality |

### Choosing the Right Model

```env
# For quick processing with decent quality
WHISPER_MODEL=base.en

# For high-quality transcription (requires more VRAM)
WHISPER_MODEL=medium.en

# For maximum accuracy (requires 10GB+ VRAM)
WHISPER_MODEL=large-v3
```

### GPU Memory Considerations

If you encounter CUDA out-of-memory errors:

```bash
# Check available GPU memory
nvidia-smi

# Use a smaller model if limited VRAM
WHISPER_MODEL=tiny.en
```

---

## Directory Configuration

### Default Directories

```env
# Where final videos are saved
OUTPUT_DIR=./output

# Where uploaded videos are stored
UPLOAD_DIR=./uploads

# Temporary files during processing
TEMP_DIR=./temp
```

### Creating Directories

```bash
# The application creates these automatically, but you can pre-create:
mkdir -p output uploads temp
```

### Custom Directory Paths

For Docker deployments, use absolute paths:

```env
OUTPUT_DIR=/app/output
UPLOAD_DIR=/app/uploads
TEMP_DIR=/app/temp
```

For local development:

```env
OUTPUT_DIR=./output
UPLOAD_DIR=./uploads
TEMP_DIR=./temp
```

---

## Docker Configuration

### docker-compose.yml Settings

```yaml
services:
  backend:
    environment:
      - NVIDIA_VISIBLE_DEVICES=all
      - NVIDIA_DRIVER_CAPABILITIES=compute,utility
      - HOST=0.0.0.0
      - PORT=8000
      - OUTPUT_DIR=/app/output
      - UPLOAD_DIR=/app/uploads
      - TEMP_DIR=/app/temp
      - LOG_LEVEL=INFO
    
    # Load API key from .env file
    env_file:
      - .env
    
    # Volumes for data persistence
    volumes:
      - ./videos:/app/videos:ro      # Input videos
      - ./output:/app/output         # Output directory
      - ./uploads:/app/uploads       # Uploaded files
```

### GPU Configuration

For NVIDIA GPUs:

```yaml
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: 1
          capabilities: [gpu]
```

### CPU-Only Mode

Remove the GPU configuration:

```yaml
services:
  backend:
    # Comment out or remove:
    # deploy:
    #   resources:
    #     reservations:
    #       devices:
    #         - driver: nvidia
```

---

## Production Setup

### Security Hardening

```env
# Production logging (less verbose)
LOG_LEVEL=WARNING

# Specific host binding
HOST=127.0.0.1
```

### HTTPS/SSL (Behind Reverse Proxy)

Use Nginx as a reverse proxy:

```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://localhost:3000;
    }
    
    location /api {
        proxy_pass http://localhost:8000;
    }
}
```

### Resource Limits

```yaml
# docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
```

---

## Advanced Configuration

### Processing Settings

These are configured in `backend/core/config.py`:

```python
# Maximum clip duration (seconds)
max_clip_duration: int = 120  # 2 minutes

# Auto-approve timeout (seconds)
auto_approve_timeout: int = 15
```

### Overriding via CLI

```bash
# Custom output directory
python cli.py --url "..." --output-dir /custom/path

# Auto-approve all selections
python cli.py --url "..." --auto-approve
```

### Batch Processing Configuration

Create a `urls.txt` file:

```text
# Comments start with #
https://youtube.com/watch?v=VIDEO1
https://youtube.com/watch?v=VIDEO2
https://youtube.com/watch?v=VIDEO3
```

Run batch:

```bash
python cli.py --batch urls.txt --auto-approve
```

---

## Verifying Configuration

### Check Environment Loading

```python
# Run this Python script
import os
from dotenv import load_dotenv

load_dotenv()

print("Configuration Check")
print("=" * 40)
print(f"GOOGLE_API_KEY: {'SET' if os.getenv('GOOGLE_API_KEY') else 'NOT SET'}")
print(f"WHISPER_MODEL: {os.getenv('WHISPER_MODEL', 'base.en')}")
print(f"OUTPUT_DIR: {os.getenv('OUTPUT_DIR', './output')}")
print(f"LOG_LEVEL: {os.getenv('LOG_LEVEL', 'INFO')}")
```

### Test API Connection

```bash
# Start the server
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000

# In another terminal, test endpoints
curl http://localhost:8000/api/health
curl http://localhost:8000/api/gpu-status
```

---

## Common Configuration Issues

### API Key Not Loaded

```bash
# Ensure .env is in the correct location
ls -la .env

# Check file contents (don't share the output!)
cat .env | grep GOOGLE_API_KEY
```

### GPU Not Detected

```bash
# Check GPU availability
python -c "import torch; print(torch.cuda.is_available())"

# List available GPUs
python -c "import torch; print(torch.cuda.device_count())"
```

### Wrong Python Environment

```bash
# Ensure virtual environment is activated
which python  # Should show venv path

# Check installed packages
pip list | grep faster-whisper
```

---

## Next Steps

- [Install.md](Install.md) - Installation instructions
- [README.md](README.md) - Quick start guide
- [Report.md](Report.md) - Technical documentation
