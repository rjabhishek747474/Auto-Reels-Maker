# Installation Guide - Auto-Reels-Maker

This guide provides detailed instructions for installing Auto-Reels-Maker on your system.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [System Requirements](#system-requirements)
3. [Installation Methods](#installation-methods)
   - [Method 1: Docker (Recommended)](#method-1-docker-recommended)
   - [Method 2: Manual Installation](#method-2-manual-installation)
4. [Platform-Specific Instructions](#platform-specific-instructions)
5. [Verifying Installation](#verifying-installation)
6. [Troubleshooting Installation](#troubleshooting-installation)

---

## Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.10+ | Backend runtime |
| FFmpeg | Latest | Video processing |
| Git | Latest | Clone repository |
| Node.js | 18+ | Frontend (optional) |

### Optional (for GPU Acceleration)

| Software | Version | Purpose |
|----------|---------|---------|
| NVIDIA Driver | 525+ | GPU support |
| CUDA | 12.1+ | GPU acceleration |
| Docker Desktop | Latest | Container runtime |

### API Keys Required

| Service | Purpose | Get Here |
|---------|---------|----------|
| Google Gemini | AI highlight selection | [Google AI Studio](https://makersuite.google.com/app/apikey) |

---

## System Requirements

### Minimum Requirements

- **CPU**: 4 cores
- **RAM**: 8 GB
- **Storage**: 10 GB free space
- **OS**: Windows 10/11, Ubuntu 20.04+, macOS 11+

### Recommended Requirements (for GPU)

- **CPU**: 8+ cores
- **RAM**: 16 GB
- **GPU**: NVIDIA RTX 3060+ with 8GB VRAM
- **Storage**: 20 GB free space (SSD recommended)

---

## Installation Methods

### Method 1: Docker (Recommended)

Docker provides the easiest setup with GPU support included.

#### Step 1: Install Docker Desktop

**Windows/macOS:**
1. Download [Docker Desktop](https://www.docker.com/products/docker-desktop/)
2. Run the installer
3. Restart your computer

**Ubuntu/Debian:**
```bash
# Update packages
sudo apt update

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add user to docker group
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt install docker-compose-plugin
```

#### Step 2: Enable GPU Support (Optional)

**For NVIDIA GPUs on Linux:**
```bash
# Install NVIDIA Container Toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list
sudo apt update
sudo apt install -y nvidia-container-toolkit
sudo systemctl restart docker
```

#### Step 3: Clone and Configure

```bash
# Clone repository
git clone https://github.com/rjabhishek747474/Auto-Reels-Maker.git
cd Auto-Reels-Maker

# Create environment file
cp .env.example .env

# Edit .env and add your API key
# GOOGLE_API_KEY=your_api_key_here
```

#### Step 4: Build and Run

```bash
# Build and start all services
docker-compose up --build

# Or run in background
docker-compose up -d --build
```

#### Step 5: Access the Application

- **Web UI**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

### Method 2: Manual Installation

For development or systems without Docker.

#### Step 1: Install Python 3.10+

**Windows:**
1. Download from [python.org](https://www.python.org/downloads/)
2. Run installer, check "Add Python to PATH"
3. Verify: `python --version`

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install python3.10 python3.10-venv python3-pip
```

**macOS:**
```bash
brew install python@3.10
```

#### Step 2: Install FFmpeg

**Windows:**
```powershell
# Using Chocolatey
choco install ffmpeg

# Or using Scoop
scoop install ffmpeg

# Or download from: https://ffmpeg.org/download.html
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

#### Step 3: Clone Repository

```bash
git clone https://github.com/rjabhishek747474/Auto-Reels-Maker.git
cd Auto-Reels-Maker
```

#### Step 4: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Activate (Linux/macOS)
source venv/bin/activate
```

#### Step 5: Install Python Dependencies

```bash
cd backend
pip install --upgrade pip
pip install -r requirements.txt
```

#### Step 6: Configure Environment

```bash
# Copy example config
cp ../.env.example ../.env

# Edit .env file with your API key
# Windows: notepad ..\.env
# Linux/macOS: nano ../.env
```

#### Step 7: Run the Application

**Run Backend API:**
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Run CLI:**
```bash
# From project root
python cli.py --url "https://youtube.com/watch?v=VIDEO_ID"
```

---

## Platform-Specific Instructions

### Windows

#### Install Visual C++ Build Tools (if needed)
Some Python packages require compilation:
1. Download [Build Tools for Visual Studio](https://visualstudio.microsoft.com/visual-cpp-build-tools/)
2. Install "C++ build tools" workload

#### PowerShell Execution Policy
```powershell
# Allow script execution
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Ubuntu/Debian

#### Install System Dependencies
```bash
sudo apt update
sudo apt install -y \
    python3.10 python3.10-venv python3-pip \
    ffmpeg libavdevice-dev libavfilter-dev \
    imagemagick libmagickwand-dev \
    fonts-liberation git wget curl
```

#### Fix ImageMagick Policy
```bash
sudo sed -i 's/rights="none" pattern="@\*"/rights="read|write" pattern="@*"/' /etc/ImageMagick-6/policy.xml
```

### macOS

#### Install Homebrew (if not installed)
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

#### Install Dependencies
```bash
brew install python@3.10 ffmpeg imagemagick
```

---

## Verifying Installation

### Check Python
```bash
python --version
# Expected: Python 3.10.x or higher
```

### Check FFmpeg
```bash
ffmpeg -version
# Should show FFmpeg version info
```

### Check GPU (if using)
```bash
# Check NVIDIA driver
nvidia-smi

# Check CUDA in Python
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```

### Test the Application
```bash
# Test health endpoint
curl http://localhost:8000/api/health

# Expected response:
# {"status": "healthy", "gpu_available": true/false}
```

---

## Troubleshooting Installation

### Python Not Found

**Windows:**
- Reinstall Python with "Add to PATH" checked
- Or manually add to PATH: `C:\Users\<user>\AppData\Local\Programs\Python\Python310`

**Linux:**
```bash
# Check if python3 exists
which python3

# Create alias if needed
alias python=python3
```

### pip Install Fails

```bash
# Upgrade pip first
python -m pip install --upgrade pip

# Install with verbose output
pip install -r requirements.txt -v
```

### FFmpeg Not Found

Ensure FFmpeg is in your system PATH:
```bash
# Check location
which ffmpeg  # Linux/macOS
where ffmpeg  # Windows
```

### CUDA Not Detected

```bash
# Check NVIDIA driver
nvidia-smi

# Reinstall PyTorch with CUDA
pip install torch --index-url https://download.pytorch.org/whl/cu121
```

### Docker GPU Not Working

```bash
# Test NVIDIA container runtime
docker run --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
```

### Permission Denied Errors

```bash
# Linux: Add user to docker group
sudo usermod -aG docker $USER
newgrp docker
```

---

## Next Steps

After installation, see:
- [Setup.md](Setup.md) - Configure environment variables
- [README.md](README.md) - Quick start guide
- [Report.md](Report.md) - Technical documentation

---

## Getting Help

If you encounter issues:
1. Check the [Troubleshooting](#troubleshooting-installation) section
2. Search existing [GitHub Issues](https://github.com/rjabhishek747474/Auto-Reels-Maker/issues)
3. Create a new issue with:
   - Your OS and version
   - Python version
   - Complete error message
   - Steps to reproduce
