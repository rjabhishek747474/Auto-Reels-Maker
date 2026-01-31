# Auto-Reels-Maker

> 🎬 AI-powered video repurposing engine that transforms long-form videos into platform-ready vertical reels for TikTok, YouTube Shorts, and Instagram Reels.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.10+-green.svg)
![Docker](https://img.shields.io/badge/docker-ready-brightgreen.svg)
![GPU](https://img.shields.io/badge/GPU-CUDA%20accelerated-orange.svg)

## ✨ Features

- 🎬 **Flexible Input**: YouTube URLs and local video files (MP4, MKV, MOV, AVI, WebM)
- 🎤 **GPU Transcription**: CUDA-accelerated Whisper for fast speech-to-text
- 🤖 **AI Highlight Selection**: Google Gemini AI finds the most engaging 2-minute segments
- ✅ **Interactive Approval**: 15-second auto-approve with regenerate/skip options
- 📝 **Auto Subtitles**: Stylized captions burned into video
- 🎯 **Smart Cropping**: Face-centered crop or motion tracking for screen recordings
- 📱 **Vertical Format**: 9:16 aspect ratio optimized for social media
- ⚙️ **Automation Ready**: CLI with batch processing support
- 🔄 **Concurrent Execution**: Unique session IDs for parallel processing
- 📦 **Clean Output**: Slugified filenames with auto cleanup

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Docker Desktop with NVIDIA GPU support (optional, for GPU acceleration)
- Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))
- FFmpeg installed on your system

### 1. Clone & Configure

```bash
git clone https://github.com/rjabhishek747474/Auto-Reels-Maker.git
cd Auto-Reels-Maker
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY
```

### 2. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 3. Run with Docker (Recommended)

```bash
# Build and start services
docker-compose up --build

# Access the UI at http://localhost:3000
# API available at http://localhost:8000
```

### 4. Use the CLI

```bash
# Process a YouTube URL
python cli.py --url "https://youtube.com/watch?v=VIDEO_ID"

# Process with auto-approve (no prompts)
python cli.py --url "https://youtube.com/watch?v=VIDEO_ID" --auto-approve

# Process local file
python cli.py --file "/path/to/video.mp4"

# Batch processing
python cli.py --batch urls.txt --auto-approve
```

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [Install.md](Install.md) | Detailed installation instructions |
| [Setup.md](Setup.md) | Environment and configuration guide |
| [Install.txt](Install.txt) | Quick install commands |
| [Report.md](Report.md) | Technical project report |

---

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐
│  Frontend (UI)  │────▶│  Backend (API)   │
│  React + Vite   │     │  FastAPI         │
│  Port 3000      │◀────│  Port 8000       │
└─────────────────┘     └────────┬─────────┘
                                 │
                    ┌────────────┴────────────┐
                    │      AI Pipeline        │
                    ├─────────────────────────┤
                    │ 1. YouTube Download     │
                    │ 2. Audio Extraction     │
                    │ 3. Whisper Transcription│
                    │ 4. Gemini Analysis      │
                    │ 5. Face/Motion Crop     │
                    │ 6. Subtitle Rendering   │
                    │ 7. Final Composition    │
                    └─────────────────────────┘
```

---

## 📁 Project Structure

```
Auto-Reels-Maker/
├── backend/
│   ├── api/              # FastAPI routes & WebSocket
│   ├── core/             # Config & session management
│   ├── services/         # Pipeline components
│   │   ├── pipeline.py        # Main orchestrator
│   │   ├── youtube_downloader.py
│   │   ├── transcription.py   # Whisper integration
│   │   ├── highlight_selector.py  # Gemini AI
│   │   ├── face_crop.py       # Smart cropping
│   │   ├── subtitles.py       # Caption rendering
│   │   └── video_editor.py    # FFmpeg wrapper
│   ├── tests/            # Test suite
│   └── main.py           # Application entry
├── frontend/
│   ├── src/              # React components
│   └── nginx.conf        # Production config
├── cli.py                # Command-line interface
├── Dockerfile            # Backend container
├── docker-compose.yml    # Multi-service config
├── .env.example          # Environment template
├── Install.md            # Installation guide
├── Setup.md              # Configuration guide
├── Install.txt           # Quick commands
└── Report.md             # Technical report
```

---

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/gpu-status` | GET | GPU availability |
| `/api/process/url` | POST | Process YouTube URL |
| `/api/process/upload` | POST | Upload & process file |
| `/api/sessions` | GET | List all sessions |
| `/api/sessions/{id}` | GET | Get session status |
| `/api/sessions/{id}/approve` | POST | Approve/regenerate/skip |
| `/api/sessions/{id}/download` | GET | Download output |
| `/ws/{session_id}` | WS | Real-time updates |

---

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Gemini API key | Required |
| `WHISPER_MODEL` | Whisper model size | `base.en` |
| `OUTPUT_DIR` | Output directory | `./output` |
| `UPLOAD_DIR` | Upload directory | `./uploads` |
| `TEMP_DIR` | Temporary files | `./temp` |
| `LOG_LEVEL` | Logging level | `INFO` |

### Whisper Models

| Model | Speed | Quality | VRAM |
|-------|-------|---------|------|
| `tiny.en` | Fastest | Good | 1GB |
| `base.en` | Fast | Better | 1GB |
| `small.en` | Medium | Great | 2GB |
| `medium.en` | Slow | Excellent | 5GB |
| `large-v3` | Slowest | Best | 10GB |

---

## ⚡ Performance

| Metric | GPU (RTX 3080) | CPU |
|--------|----------------|-----|
| Transcription (5min video) | ~30s | ~5min |
| Full pipeline (5min video) | ~3min | ~15min |

---

## 🔒 Security

This project follows security best practices:

- ✅ **No hardcoded secrets**: All sensitive data uses environment variables
- ✅ **`.env` excluded from git**: API keys never committed to repository
- ✅ **Example config provided**: `.env.example` contains only placeholders
- ✅ **Input validation**: All user inputs sanitized
- ✅ **Session isolation**: Each processing job has unique session ID

### Security Checklist

1. Never commit `.env` files to version control
2. Regenerate API keys if accidentally exposed
3. Use environment variables for all secrets
4. Keep dependencies updated for security patches

---

## 🔧 Troubleshooting

### CUDA Not Available

```bash
# Check GPU visibility in Docker
docker run --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
```

### No Subtitles Rendered

Ensure ImageMagick policy allows file operations:
```bash
sudo sed -i 's/rights="none" pattern="@\*"/rights="read|write" pattern="@*"/' /etc/ImageMagick-6/policy.xml
```

### API Key Issues

Verify your Gemini API key is set correctly:
```bash
# Linux/macOS
echo $GOOGLE_API_KEY

# Windows PowerShell
$env:GOOGLE_API_KEY
```

### FFmpeg Not Found

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows
choco install ffmpeg
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [Faster Whisper](https://github.com/guillaumekln/faster-whisper) for GPU-accelerated transcription
- [Google Gemini](https://ai.google.dev/) for AI highlight selection
- [MoviePy](https://zulko.github.io/moviepy/) for video editing
- [PyTubeFix](https://github.com/JuanBindez/pytubefix) for YouTube downloads

---

Built with ❤️ for content creators who value their time.
