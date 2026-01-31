# Technical Report - Auto-Reels-Maker

## AI-Powered Video Repurposing Engine

**Version:** 1.0.0  
**Date:** January 2026  
**Repository:** https://github.com/rjabhishek747474/Auto-Reels-Maker

---

## Executive Summary

Auto-Reels-Maker is an AI-powered video processing pipeline that automatically transforms long-form video content into short, engaging vertical reels optimized for social media platforms like TikTok, YouTube Shorts, and Instagram Reels.

The system leverages:
- **Google Gemini AI** for intelligent highlight detection
- **Faster Whisper** for GPU-accelerated transcription
- **OpenCV** for smart face-tracking crop
- **MoviePy/FFmpeg** for video composition

---

## Table of Contents

1. [Problem Statement](#problem-statement)
2. [Solution Architecture](#solution-architecture)
3. [Technology Stack](#technology-stack)
4. [AI Pipeline](#ai-pipeline)
5. [API Design](#api-design)
6. [Performance Metrics](#performance-metrics)
7. [Security Measures](#security-measures)
8. [Deployment Options](#deployment-options)
9. [Future Enhancements](#future-enhancements)
10. [Conclusion](#conclusion)

---

## Problem Statement

### The Challenge

Content creators face a significant challenge: repurposing long-form content (podcasts, interviews, tutorials) into short-form vertical videos is:

1. **Time-consuming**: Manual editing can take hours per video
2. **Skill-intensive**: Requires video editing expertise
3. **Subjective**: Identifying "engaging" moments is difficult
4. **Repetitive**: Same workflow repeated for each video

### Market Need

- TikTok has 1.5+ billion monthly active users
- YouTube Shorts receives 50+ billion daily views
- Instagram Reels reach is 2x higher than standard posts
- Content creators need efficient repurposing tools

---

## Solution Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      AUTO-REELS-MAKER                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│  │   Frontend  │    │   Backend   │    │  AI Engine  │     │
│  │  React+Vite │◄──►│   FastAPI   │◄──►│   Gemini    │     │
│  │   Port 3000 │    │   Port 8000 │    │   Whisper   │     │
│  └─────────────┘    └──────┬──────┘    └─────────────┘     │
│                            │                                │
│                     ┌──────┴──────┐                        │
│                     │   Storage   │                        │
│                     │  /uploads   │                        │
│                     │  /output    │                        │
│                     └─────────────┘                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Component Breakdown

| Component | Technology | Purpose |
|-----------|------------|---------|
| Frontend | React + Vite | Web-based user interface |
| Backend | FastAPI + Python | REST API and WebSocket server |
| Transcription | Faster Whisper | Speech-to-text conversion |
| AI Analysis | Google Gemini | Highlight selection |
| Video Processing | MoviePy + FFmpeg | Video editing and composition |
| Face Detection | OpenCV | Smart cropping |

---

## Technology Stack

### Backend Technologies

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.10+ | Primary language |
| FastAPI | 0.109.0 | Web framework |
| Uvicorn | 0.27.0 | ASGI server |
| Faster Whisper | 1.0.1 | GPU transcription |
| Google Generative AI | 0.3.2 | Gemini API client |
| MoviePy | 1.0.3 | Video editing |
| OpenCV | 4.9.0 | Computer vision |
| PyTorch | 2.7.1 | ML framework |
| PyTubeFix | 9.1.1 | YouTube downloads |

### Frontend Technologies

| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.x | UI framework |
| Vite | Latest | Build tool |
| Nginx | Latest | Production server |

### Infrastructure

| Technology | Purpose |
|------------|---------|
| Docker | Containerization |
| Docker Compose | Multi-container orchestration |
| NVIDIA CUDA | GPU acceleration |
| FFmpeg | Video encoding |

---

## AI Pipeline

### Pipeline Stages

```
┌─────────────────────────────────────────────────────────────┐
│                     PROCESSING PIPELINE                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. INPUT             2. DOWNLOAD           3. EXTRACT      │
│  ┌──────────┐        ┌──────────┐          ┌──────────┐    │
│  │ YouTube  │───────►│ PyTube   │─────────►│  Audio   │    │
│  │   URL    │        │ Download │          │ (WAV)    │    │
│  └──────────┘        └──────────┘          └────┬─────┘    │
│                                                  │          │
│  4. TRANSCRIBE        5. ANALYZE            6. SELECT      │
│  ┌──────────┐        ┌──────────┐          ┌──────────┐    │
│  │ Whisper  │───────►│ Gemini   │─────────►│ Best 2   │    │
│  │  (GPU)   │        │   AI     │          │ Minutes  │    │
│  └──────────┘        └──────────┘          └────┬─────┘    │
│                                                  │          │
│  7. APPROVE           8. CROP               9. SUBTITLE    │
│  ┌──────────┐        ┌──────────┐          ┌──────────┐    │
│  │  User    │───────►│  Face    │─────────►│  Burn    │    │
│  │ Confirm  │        │ Tracking │          │ Captions │    │
│  └──────────┘        └──────────┘          └────┬─────┘    │
│                                                  │          │
│                      10. OUTPUT                  │          │
│                     ┌──────────┐                 │          │
│                     │  9:16    │◄────────────────┘          │
│                     │  Reel    │                            │
│                     └──────────┘                            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Stage Details

#### 1. YouTube Download (youtube_downloader.py)
- Downloads best quality video using PyTubeFix
- Supports multiple video formats
- Handles age-restricted content

#### 2. Audio Extraction
- Extracts audio track from video
- Converts to WAV format for Whisper
- Normalizes audio levels

#### 3. Transcription (transcription.py)
- Uses Faster Whisper for GPU acceleration
- Word-level timestamps for precision
- Supports multiple Whisper model sizes

#### 4. AI Highlight Selection (highlight_selector.py)
- Sends transcript to Gemini AI
- Prompts for engaging segment identification
- Returns multiple highlight candidates with scores

#### 5. User Approval
- Displays selected segments with timestamps
- 15-second auto-approve timeout
- Options: approve, regenerate, skip

#### 6. Smart Cropping (face_crop.py)
- OpenCV face detection
- Tracks face position throughout clip
- Centers crop on speaker(s)

#### 7. Subtitle Rendering (subtitles.py)
- Generates styled captions
- Word-by-word highlighting
- Customizable styling

#### 8. Final Composition (video_editor.py)
- Combines all elements
- Exports as 9:16 vertical video
- Hardware-accelerated encoding

---

## API Design

### RESTful Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/gpu-status` | GET | GPU availability |
| `/api/process/url` | POST | Process YouTube URL |
| `/api/process/upload` | POST | Upload & process file |
| `/api/sessions` | GET | List all sessions |
| `/api/sessions/{id}` | GET | Session status |
| `/api/sessions/{id}/approve` | POST | Approve selection |
| `/api/sessions/{id}/download` | GET | Download output |

### WebSocket Events

| Event | Direction | Purpose |
|-------|-----------|---------|
| `progress` | Server→Client | Processing updates |
| `highlight_ready` | Server→Client | Approval needed |
| `approval` | Client→Server | User decision |
| `complete` | Server→Client | Processing done |
| `error` | Server→Client | Error notification |

### Session Management

- Each processing job gets unique session ID
- Sessions track state through pipeline
- Enables concurrent processing
- Automatic cleanup after completion

---

## Performance Metrics

### Processing Speed

| Video Length | GPU (RTX 3080) | CPU Only |
|--------------|----------------|----------|
| 5 minutes | ~3 min | ~15 min |
| 10 minutes | ~5 min | ~25 min |
| 30 minutes | ~12 min | ~60 min |

### Transcription Performance

| Model | 5-min Video (GPU) | 5-min Video (CPU) |
|-------|-------------------|-------------------|
| tiny.en | ~10s | ~1 min |
| base.en | ~20s | ~3 min |
| small.en | ~45s | ~8 min |
| medium.en | ~90s | ~15 min |

### Resource Usage

| Resource | Typical Usage |
|----------|---------------|
| CPU | 40-80% (multi-core) |
| RAM | 4-8 GB |
| VRAM | 2-8 GB (model dependent) |
| Disk | 2-5 GB per video |

---

## Security Measures

### Implemented Security

| Category | Measure |
|----------|---------|
| Secrets | Environment variables only |
| API Keys | Never in source code |
| Git | .env excluded via .gitignore |
| Input | URL and file validation |
| Sessions | Unique IDs, isolated storage |
| Files | Temporary file cleanup |

### Security Recommendations

1. **Rotate API keys** periodically
2. **Use HTTPS** in production
3. **Limit file upload sizes**
4. **Implement rate limiting**
5. **Add authentication** for production

### Code Security Audit

```
✓ No hardcoded credentials
✓ .env properly gitignored
✓ Input validation on all endpoints
✓ Secure file handling
✓ Session isolation
```

---

## Deployment Options

### Option 1: Docker Compose (Recommended)

```bash
docker-compose up --build
```

Advantages:
- GPU support included
- All dependencies bundled
- Easy scaling
- Consistent environment

### Option 2: Manual Deployment

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Advantages:
- Direct hardware access
- Easier debugging
- Lower overhead

### Option 3: Cloud Deployment

Compatible platforms:
- AWS EC2 (GPU instances)
- Google Cloud Compute Engine
- Azure VMs with NVIDIA GPUs
- DigitalOcean GPU Droplets

---

## Future Enhancements

### Planned Features

| Feature | Priority | Status |
|---------|----------|--------|
| Multi-language support | High | Planned |
| Custom crop regions | Medium | Planned |
| Batch YouTube playlists | Medium | Planned |
| Caption style presets | Low | Planned |
| Cloud storage integration | Low | Planned |

### Technical Improvements

1. **Streaming output**: Start playback before completion
2. **Distributed processing**: Multi-GPU support
3. **Caching**: Reuse transcriptions
4. **Webhooks**: Notify on completion

---

## Conclusion

Auto-Reels-Maker successfully addresses the content repurposing challenge by:

1. **Automating** the tedious manual editing process
2. **Leveraging AI** for intelligent highlight selection
3. **Accelerating** processing with GPU support
4. **Simplifying** deployment with Docker

### Key Achievements

- ✅ End-to-end automation from URL to finished reel
- ✅ AI-powered highlight detection
- ✅ GPU-accelerated transcription
- ✅ Smart face-tracking crop
- ✅ Stylized auto-captions
- ✅ Interactive approval workflow
- ✅ REST API + WebSocket real-time updates
- ✅ CLI for batch processing

### Impact

Content creators can now transform a 30-minute video into a polished vertical reel in under 15 minutes with minimal manual intervention.

---

## Appendix

### A. File Structure

```
Auto-Reels-Maker/
├── backend/
│   ├── api/
│   │   ├── routes.py
│   │   └── websocket.py
│   ├── core/
│   │   ├── config.py
│   │   └── session.py
│   ├── services/
│   │   ├── pipeline.py
│   │   ├── youtube_downloader.py
│   │   ├── transcription.py
│   │   ├── highlight_selector.py
│   │   ├── face_crop.py
│   │   ├── subtitles.py
│   │   └── video_editor.py
│   ├── tests/
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── nginx.conf
├── cli.py
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── README.md
├── Install.md
├── Setup.md
├── Install.txt
└── Report.md
```

### B. Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| GOOGLE_API_KEY | Yes | - | Gemini API key |
| WHISPER_MODEL | No | base.en | Model size |
| OUTPUT_DIR | No | ./output | Output path |
| UPLOAD_DIR | No | ./uploads | Upload path |
| TEMP_DIR | No | ./temp | Temp path |
| LOG_LEVEL | No | INFO | Log verbosity |
| HOST | No | 0.0.0.0 | Server host |
| PORT | No | 8000 | Server port |

### C. References

- [Faster Whisper](https://github.com/guillaumekln/faster-whisper)
- [Google Gemini API](https://ai.google.dev/)
- [MoviePy Documentation](https://zulko.github.io/moviepy/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Docker Documentation](https://docs.docker.com/)

---

*Report generated for Auto-Reels-Maker v1.0.0*
