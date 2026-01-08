@echo off
echo ========================================
echo   Video to Documentation - Starting
echo ========================================
echo.

cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if FFmpeg is available
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo WARNING: FFmpeg not found. Video processing will not work.
    echo Install FFmpeg: winget install ffmpeg
    echo.
)

REM Create directories
if not exist "backend\uploads" mkdir backend\uploads
if not exist "backend\outputs" mkdir backend\outputs

REM Check for .env file
if not exist "backend\.env" (
    echo.
    echo WARNING: backend\.env file not found!
    echo Create it with your OpenRouter API key:
    echo.
    echo   OPENROUTER_API_KEY=your_key_here
    echo   LLM_MODEL=z-ai/glm-4.7
    echo.
)

echo Starting server on http://localhost:8000
echo Press Ctrl+C to stop
echo.

cd backend
python main.py
