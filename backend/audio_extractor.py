import subprocess
import os
import shutil
from pathlib import Path


def find_ffmpeg():
    """Find FFmpeg executable, checking common installation paths."""
    # Check if ffmpeg is in PATH
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg
    
    # Check WinGet installation path
    winget_path = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    if winget_path.exists():
        for ffmpeg_dir in winget_path.glob("Gyan.FFmpeg*"):
            for bin_path in ffmpeg_dir.rglob("ffmpeg.exe"):
                return str(bin_path)
    
    # Check Program Files
    program_files = [
        Path("C:/Program Files/ffmpeg/bin/ffmpeg.exe"),
        Path("C:/Program Files (x86)/ffmpeg/bin/ffmpeg.exe"),
        Path("C:/ffmpeg/bin/ffmpeg.exe"),
    ]
    for path in program_files:
        if path.exists():
            return str(path)
    
    raise RuntimeError(
        "FFmpeg not found. Please install it:\n"
        "  winget install ffmpeg\n"
        "Then restart your terminal."
    )


def find_ffprobe():
    """Find FFprobe executable."""
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        return ffprobe
    
    # Get ffprobe from same directory as ffmpeg
    ffmpeg_path = find_ffmpeg()
    ffprobe_path = Path(ffmpeg_path).parent / "ffprobe.exe"
    if ffprobe_path.exists():
        return str(ffprobe_path)
    
    return "ffprobe"


def extract_audio(video_path: str, output_path: str = None) -> str:
    """
    Extract audio from video using FFmpeg.
    Returns path to the extracted audio file.
    """
    video_path = Path(video_path)
    
    if output_path is None:
        output_path = video_path.with_suffix(".wav")
    else:
        output_path = Path(output_path)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    ffmpeg = find_ffmpeg()
    
    cmd = [
        ffmpeg,
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        "-y",
        str(output_path)
    ]
    
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg error: {result.stderr}")
    
    return str(output_path)


def get_video_duration(video_path: str) -> float:
    """Get video duration in seconds using FFprobe."""
    ffprobe = find_ffprobe()
    
    cmd = [
        ffprobe,
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        raise RuntimeError(f"FFprobe error: {result.stderr}")
    
    return float(result.stdout.strip())
