# Architecture Documentation

## System Overview

The Video-to-Documentation pipeline is a multi-stage system that transforms French technical videos into comprehensive English documentation through AI-powered analysis.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     Web Frontend (HTML/CSS/JS)                       │   │
│  │  - Video upload interface                                            │   │
│  │  - Real-time progress tracking                                       │   │
│  │  - Result preview and download                                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼ HTTP/REST
┌─────────────────────────────────────────────────────────────────────────────┐
│                              API LAYER                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     FastAPI Server (main.py)                         │   │
│  │  Endpoints:                                                          │   │
│  │  - POST /api/upload     → Start processing                           │   │
│  │  - GET  /api/status/:id → Get job status                             │   │
│  │  - GET  /api/download/:id → Download result                          │   │
│  │  - GET  /api/result/:id → Get full content                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼ Background Task
┌─────────────────────────────────────────────────────────────────────────────┐
│                           PROCESSING LAYER                                  │
│                                                                             │
│  ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐      │
│  │ Audio Extraction │───▶│   Transcription  │───▶│ Visual Analysis  │      │
│  │   (FFmpeg)       │    │   (WhisperX)     │    │ (Frame Extract)  │      │
│  └──────────────────┘    └──────────────────┘    └──────────────────┘      │
│                                                           │                 │
│                                                           ▼                 │
│                                                  ┌──────────────────┐       │
│                                                  │ Gemini Vision    │       │
│                                                  │ (Frame Analysis) │       │
│                                                  └──────────────────┘       │
│                                                           │                 │
│                                                           ▼                 │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      LLM Pipeline (5 Stages)                         │   │
│  │  Stage 1 → Stage 2 → Stage 3 → Stage 4 → Stage 5                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           EXTERNAL SERVICES                                 │
│  ┌──────────────────┐    ┌──────────────────┐                              │
│  │    OpenRouter    │    │  HuggingFace     │                              │
│  │  (Gemini API)    │    │  (Model Cache)   │                              │
│  └──────────────────┘    └──────────────────┘                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Web Frontend (`frontend/`)

**Technology:** Vanilla HTML/CSS/JavaScript

**Responsibilities:**
- Provide user interface for video upload
- Display real-time processing progress
- Show preview of generated documentation
- Enable download of final Markdown file

**Key Files:**
- `index.html` - Main page structure
- `styles.css` - Visual styling
- `script.js` - Upload logic and polling

### 2. FastAPI Server (`backend/main.py`)

**Technology:** FastAPI with Uvicorn

**Responsibilities:**
- Handle HTTP requests
- Validate file uploads
- Manage background processing tasks
- Track job status
- Serve static frontend files

**Key Features:**
- CORS enabled for local development
- Async request handling
- Background task execution
- File upload with size limits

### 3. Audio Extractor (`backend/audio_extractor.py`)

**Technology:** FFmpeg

**Responsibilities:**
- Extract audio track from video files
- Convert to WAV format (16kHz, mono)
- Handle various video formats

**Process:**
```
Input: video.mp4
  │
  ▼ FFmpeg
  │ -vn (no video)
  │ -acodec pcm_s16le
  │ -ar 16000 (sample rate)
  │ -ac 1 (mono)
  │
Output: audio.wav
```

### 4. Transcriber (`backend/transcriber.py`)

**Technology:** WhisperX with CUDA acceleration

**Responsibilities:**
- Transcribe French audio to text
- Generate word-level timestamps
- Perform speaker diarization (optional)

**Models Used:**
- Whisper (small/medium/large-v3)
- Alignment model for timestamps
- Pyannote for speaker diarization

**Output Format:**
```python
{
    "segments": [
        {
            "start": 0.0,
            "end": 2.5,
            "text": "Bonjour, aujourd'hui nous allons...",
            "speaker": "SPEAKER_00"
        },
        ...
    ]
}
```

### 5. Frame Extractor (`backend/frame_extractor.py`)

**Technology:** FFmpeg + Regex pattern matching

**Responsibilities:**
- Identify visual cue moments in transcript
- Extract frames at those timestamps
- Limit frame count for API efficiency

**Visual Cue Patterns:**
- Direct references: "as you can see", "look at", "regardez"
- Code references: "this code", "the terminal", "ce code"
- UI references: "this diagram", "the interface", "l'écran"

**Process:**
```
Transcript segments
       │
       ▼ Pattern matching
       │
Visual cue timestamps
       │
       ▼ FFmpeg frame extraction
       │
JPEG frames (max 15)
```

### 6. Visual Analyzer (`backend/visual_analyzer.py`)

**Technology:** OpenRouter API with Gemini Vision

**Responsibilities:**
- Analyze extracted frames for technical content
- Extract code from screenshots
- Describe diagrams and UI elements
- Capture terminal output

**Analysis Focus:**
1. Code snippets (with language detection)
2. Terminal/console output
3. Diagrams and flowcharts
4. UI elements and forms
5. Text and slide content

### 7. LLM Pipeline (`backend/llm_pipeline.py`)

**Technology:** OpenRouter API with Gemini Flash

**5-Stage Processing:**

```
┌─────────────────────────────────────────────────────────────────┐
│                        STAGE 1                                  │
│              Translation & Extraction                           │
│  - Translate French → English                                   │
│  - Extract all technical entities                               │
│  - Capture code snippets                                        │
│  - Document metrics and configurations                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        STAGE 2                                  │
│              Architecture Reconstruction                        │
│  - Generate system diagrams                                     │
│  - Map component relationships                                  │
│  - Document data flows                                          │
│  - Reconstruct code logic                                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        STAGE 3                                  │
│              Critical Analysis                                  │
│  - Identify bugs and errors                                     │
│  - Find performance bottlenecks                                 │
│  - Detect security issues                                       │
│  - Assess scalability                                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        STAGE 4                                  │
│              Solutions Roadmap                                  │
│  - Prioritize fixes                                             │
│  - Provide implementation steps                                 │
│  - Recommend alternatives                                       │
│  - Estimate effort                                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        STAGE 5                                  │
│              Final Document Generation                          │
│  - Combine all analyses                                         │
│  - Create executive summary                                     │
│  - Organize with hierarchy                                      │
│  - Add glossary                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
Video File (.mp4)
     │
     ├──────────────────────────────────────┐
     │                                      │
     ▼                                      ▼
  Audio                              Visual Frames
     │                                      │
     ▼                                      ▼
Transcript                          Frame Analysis
(French)                            (Code, Diagrams)
     │                                      │
     └──────────────┬───────────────────────┘
                    │
                    ▼
           Combined Context
                    │
                    ▼
         ┌─────────────────┐
         │  LLM Pipeline   │
         │   (5 Stages)    │
         └─────────────────┘
                    │
                    ▼
          Markdown Document
```

## Configuration Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         .env File                               │
│  OPENROUTER_API_KEY=sk-or-v1-...                               │
│  LLM_MODEL=google/gemini-flash-1.5                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       config.py                                 │
│  - Loads environment variables                                  │
│  - Defines defaults                                             │
│  - Provides Config class                                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
         main.py      llm_pipeline.py   visual_analyzer.py
```

## Error Handling

### Graceful Degradation
- If visual analysis fails → Continue with audio only
- If frame extraction fails → Log warning, skip frames
- If single LLM stage fails → Retry with truncated input

### Cleanup Strategy
- Temporary files deleted after processing
- Frames cleaned up after analysis
- Uploads removed after completion

## Performance Considerations

### GPU Utilization
- WhisperX uses CUDA for transcription
- Batch processing for efficiency
- Model loaded once, reused

### API Rate Limiting
- Controlled concurrency for vision API (max 2-3)
- Chunking for large transcripts
- Emergency truncation for API limits

### Memory Management
- Streaming file uploads
- Frame extraction with limits
- Incremental processing
