# 🎬 Video-to-Documentation AI Pipeline

> **Transform French technical videos into comprehensive English documentation with AI-powered analysis**

A powerful end-to-end pipeline that extracts audio and visual content from technical videos, transcribes French speech, analyzes on-screen code/diagrams, and generates detailed technical documentation with issue analysis and improvement recommendations.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)
![CUDA](https://img.shields.io/badge/CUDA-12.4-76B900.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

---

## 📋 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [API Reference](#-api-reference)
- [Pipeline Stages](#-pipeline-stages)
- [Output Format](#-output-format)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [License](#-license)

---

## ✨ Features

### Core Capabilities
- **🎤 French Speech Transcription** - WhisperX with word-level timestamps and speaker diarization
- **🖼️ Visual Content Extraction** - Automatic frame capture at key moments (code, diagrams, UI)
- **🔍 AI Vision Analysis** - Gemini Vision extracts code, terminal output, and diagrams from frames
- **🌐 French → English Translation** - Context-aware technical translation
- **📊 5-Stage Analysis Pipeline** - Comprehensive extraction, architecture mapping, issue identification, and solution roadmap
- **⚡ GPU Acceleration** - CUDA-enabled for fast transcription on NVIDIA GPUs

### Output Includes
- Complete English translation of all spoken content
- Reconstructed code snippets from audio and visual sources
- System architecture diagrams (ASCII)
- Technology stack inventory
- Issue analysis with severity ratings
- Prioritized improvement roadmap
- Glossary of technical terms

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        VIDEO-TO-DOCS PIPELINE                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │  Video   │───▶│  FFmpeg  │───▶│  WhisperX    │───▶│  Frame Extractor │  │
│  │  Upload  │    │  Audio   │    │  Transcribe  │    │  (Visual Cues)   │  │
│  └──────────┘    │  Extract │    │  French      │    └────────┬─────────┘  │
│                  └──────────┘    └──────────────┘             │            │
│                                                               ▼            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                      Gemini Vision Analysis                          │  │
│  │                   (Code, Diagrams, Terminal, UI)                     │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                    │                                       │
│                                    ▼                                       │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                    5-STAGE LLM PIPELINE                              │  │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐    │  │
│  │  │Stage 1  │─▶│Stage 2  │─▶│Stage 3  │─▶│Stage 4  │─▶│Stage 5  │    │  │
│  │  │Translate│  │Architect│  │Analyze  │  │Solutions│  │Document │    │  │
│  │  │Extract  │  │Reconstrt│  │Issues   │  │Roadmap  │  │Generate │    │  │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘    │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                    │                                       │
│                                    ▼                                       │
│                         ┌──────────────────┐                               │
│                         │  Markdown Output │                               │
│                         │  (Comprehensive) │                               │
│                         └──────────────────┘                               │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Component Overview

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Web Frontend** | HTML/CSS/JS | Video upload & progress tracking |
| **API Server** | FastAPI | REST API & pipeline orchestration |
| **Audio Extraction** | FFmpeg | Extract audio from video files |
| **Transcription** | WhisperX + CUDA | French speech-to-text with timestamps |
| **Frame Extraction** | FFmpeg | Capture frames at visual cue moments |
| **Vision Analysis** | Gemini Vision | Extract code/diagrams from frames |
| **LLM Pipeline** | Gemini Flash | 5-stage analysis and documentation |

---

## 📦 Prerequisites

### Required Software
- **Python 3.11** (3.12+ not recommended due to PyTorch compatibility)
- **FFmpeg** - For audio/video processing
- **NVIDIA GPU** (Optional but recommended) - For CUDA acceleration
- **CUDA Toolkit 12.4** (If using GPU)

### API Keys Required
- **OpenRouter API Key** - For Gemini LLM access ([Get one here](https://openrouter.ai/keys))

### Hardware Requirements
| Configuration | VRAM | Whisper Model | Performance |
|---------------|------|---------------|-------------|
| Minimum | 4GB | `small` | ~2x realtime |
| Recommended | 6GB | `medium` | ~4x realtime |
| Optimal | 8GB+ | `large-v3` | ~6x realtime |

---

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/video-to-docs.git
cd video-to-docs
```

### 2. Install FFmpeg

**Windows (WinGet):**
```powershell
winget install ffmpeg
```

**Windows (Chocolatey):**
```powershell
choco install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt update && sudo apt install ffmpeg
```

### 3. Create Python Virtual Environment

```bash
# Create virtual environment with Python 3.11
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (Linux/macOS)
source venv/bin/activate
```

### 4. Install PyTorch with CUDA (GPU)

```bash
# For CUDA 12.4 (recommended)
pip install torch==2.6.0+cu124 torchaudio==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124

# For CPU only
pip install torch torchaudio
```

### 5. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 6. Configure Environment

```bash
# Copy template
cp env_template.txt .env

# Edit with your API key
# Windows
notepad .env

# Linux/macOS
nano .env
```

Set your OpenRouter API key:
```env
OPENROUTER_API_KEY=sk-or-v1-your-api-key-here
LLM_MODEL=google/gemini-flash-1.5
```

---

## ⚙️ Configuration

### Environment Variables (`.env`)

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENROUTER_API_KEY` | Your OpenRouter API key | Required |
| `LLM_MODEL` | LLM model to use | `google/gemini-flash-1.5` |

### Application Config (`config.py`)

| Setting | Description | Default |
|---------|-------------|---------|
| `WHISPER_MODEL` | Whisper model size | `small` |
| `WHISPER_DEVICE` | `cuda` or `cpu` | `cuda` |
| `WHISPER_COMPUTE_TYPE` | `float16` or `int8` | `int8` |
| `WHISPER_BATCH_SIZE` | Batch size for transcription | `4` |
| `MAX_FILE_SIZE_MB` | Maximum upload size | `500` |
| `ALLOWED_EXTENSIONS` | Accepted video formats | `.mp4, .mov, .mkv, .avi, .webm, .m4v` |

### Whisper Model Selection

| Model | VRAM Required | Relative Speed | Quality |
|-------|---------------|----------------|---------|
| `tiny` | ~1GB | Fastest | Low |
| `base` | ~1GB | Very Fast | Fair |
| `small` | ~2GB | Fast | Good |
| `medium` | ~5GB | Medium | Very Good |
| `large-v3` | ~10GB | Slow | Excellent |

---

## 🎯 Usage

### Starting the Server

```bash
cd backend
python main.py
```

The server will start at `http://localhost:8000`

### Using the Web Interface

1. Open `http://localhost:8000` in your browser
2. Click "Choose Video" and select a French technical video
3. Click "Upload & Process"
4. Watch the progress through all stages
5. Download the generated Markdown documentation

### Using the API

```bash
# Upload a video
curl -X POST "http://localhost:8000/api/upload" \
  -F "video=@your_video.mp4"

# Response: {"job_id": "uuid-here", "status": "processing_started"}

# Check status
curl "http://localhost:8000/api/status/{job_id}"

# Download result
curl "http://localhost:8000/api/download/{job_id}" -o documentation.md
```

---

## 📡 API Reference

### Endpoints

#### `POST /api/upload`
Upload a video file and start processing.

**Request:**
- `Content-Type: multipart/form-data`
- `video`: Video file (max 500MB)

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing_started"
}
```

#### `GET /api/status/{job_id}`
Get processing status.

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "progress": 65,
  "current_step": "Stage 3/5: Analyzing issues and inefficiencies...",
  "error": null
}
```

**Status Values:**
- `uploaded` - File received
- `processing` - Pipeline running
- `completed` - Documentation ready
- `error` - Processing failed

#### `GET /api/download/{job_id}`
Download the generated Markdown file.

**Response:** Markdown file download

#### `GET /api/result/{job_id}`
Get the full documentation content as JSON.

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "content": "# System Analysis...(full markdown content)"
}
```

---

## 🔄 Pipeline Stages

### Stage 1: Translation & Extraction
- Translates French transcript to English
- Extracts all technical entities (classes, functions, APIs)
- Captures all code snippets from audio and visual sources
- Documents all numbers, metrics, and configurations
- Creates technology stack inventory

### Stage 2: Architecture Reconstruction
- Generates system architecture diagrams (ASCII)
- Maps component relationships and dependencies
- Documents data flows and transformations
- Identifies integration points
- Reconstructs code logic with pseudocode

### Stage 3: Critical Analysis
- Identifies bugs and errors
- Finds performance bottlenecks
- Analyzes cost inefficiencies
- Detects security vulnerabilities
- Assesses scalability limitations
- Suggests better alternatives

### Stage 4: Solutions Roadmap
- Prioritizes fixes by impact and effort
- Provides specific implementation steps
- Recommends tool replacements
- Creates performance optimization plan
- Estimates resource requirements

### Stage 5: Final Document Generation
- Combines all analysis into comprehensive document
- Includes executive summary
- Organizes with clear hierarchy
- Adds glossary and quick reference

---

## 📄 Output Format

The generated documentation follows this structure:

```markdown
# [Project Name]: Comprehensive Analysis & Improvement Plan

## Executive Summary
- Key findings at a glance
- Top 5 priority actions

## Part 1: System Documentation
- System Overview
- Architecture (with diagrams)
- Technology Stack
- Data Architecture
- Workflows
- Code Reference

## Part 2: Issue Analysis
- Critical Issues
- High/Medium/Low Priority Issues
- Performance Analysis
- Cost Analysis
- Security Analysis

## Part 3: Improvement Roadmap
- Tier 1: Immediate Actions
- Tier 2: Short-term (2 weeks)
- Tier 3: Medium-term (1 month)
- Tier 4: Long-term (1 quarter)
- Tool Recommendations

## Part 4: Reference
- Glossary
- Quick Reference Card
- Metrics & KPIs

## Appendices
- Complete Issue Registry
- Complete Solution Registry
```

---

## 🔧 Troubleshooting

### Common Issues

#### "Illegal header value b'Bearer '"
**Cause:** API key not loaded from `.env` file (often due to UTF-8 BOM)

**Fix:**
```powershell
# Windows PowerShell - Remove BOM
$content = Get-Content backend/.env -Raw
[System.IO.File]::WriteAllText("backend/.env", $content, [System.Text.UTF8Encoding]::new($false))
```

#### "CUDA out of memory"
**Cause:** Whisper model too large for GPU VRAM

**Fix:** In `config.py`:
```python
WHISPER_MODEL = "small"  # Use smaller model
WHISPER_COMPUTE_TYPE = "int8"  # Use quantization
```

#### "FFmpeg not found"
**Cause:** FFmpeg not in system PATH

**Fix:**
```powershell
# Windows - Add to PATH or install via WinGet
winget install ffmpeg
# Restart terminal after installation
```

#### "ModuleNotFoundError: No module named 'whisperx'"
**Cause:** Dependencies not installed in correct environment

**Fix:**
```bash
# Ensure virtual environment is activated
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/macOS

# Reinstall
pip install -r backend/requirements.txt
```

#### PyTorch weights_only Warning
**Cause:** PyTorch 2.6+ changed security defaults

**Fix:** Already handled by `torch_fix.py` - ensure it's imported first in `main.py`

---

## 📁 Project Structure

```
video-to-docs/
├── backend/
│   ├── main.py              # FastAPI server & pipeline orchestration
│   ├── config.py            # Configuration settings
│   ├── audio_extractor.py   # FFmpeg audio extraction
│   ├── transcriber.py       # WhisperX transcription
│   ├── frame_extractor.py   # Visual cue detection & frame capture
│   ├── visual_analyzer.py   # Gemini Vision analysis
│   ├── llm_pipeline.py      # 5-stage LLM processing
│   ├── torch_fix.py         # PyTorch 2.6+ compatibility
│   ├── requirements.txt     # Python dependencies
│   ├── .env                 # Environment variables (create from template)
│   ├── env_template.txt     # Environment template
│   ├── uploads/             # Temporary upload storage
│   └── outputs/             # Generated documentation
├── frontend/
│   ├── index.html           # Web interface
│   ├── styles.css           # Styling
│   └── script.js            # Frontend logic
├── README.md                # This file
├── CONTRIBUTING.md          # Contribution guidelines
├── LICENSE                  # MIT License
└── .gitignore               # Git ignore rules
```

---

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Development Setup

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Run tests (if available)
5. Commit: `git commit -m 'Add amazing feature'`
6. Push: `git push origin feature/amazing-feature`
7. Open a Pull Request

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [WhisperX](https://github.com/m-bain/whisperX) - Fast automatic speech recognition
- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [OpenRouter](https://openrouter.ai/) - LLM API gateway
- [FFmpeg](https://ffmpeg.org/) - Multimedia processing

---

## 📞 Support

- **Issues:** [GitHub Issues](https://github.com/yourusername/video-to-docs/issues)
- **Discussions:** [GitHub Discussions](https://github.com/yourusername/video-to-docs/discussions)

---

<p align="center">
  Made with ❤️ for developers who watch too many French tech tutorials
</p>
