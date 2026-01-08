"""
Frame extraction module - extracts video frames at key moments identified from transcript.
Uses audio cues to determine when visual content is likely being shown.
"""

import subprocess
import os
import re
import base64
import shutil
from pathlib import Path
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass


def find_ffmpeg():
    """Find FFmpeg executable, checking common installation paths."""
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
    
    return "ffmpeg"  # Fallback - hope it's in PATH


@dataclass
class FrameCapture:
    """Represents a captured frame with context."""
    timestamp: float  # Seconds into video
    frame_path: str   # Path to extracted frame
    trigger: str      # What triggered this capture (visual cue phrase)
    context: str      # Surrounding transcript text


# Phrases that indicate visual content is being shown
VISUAL_CUE_PHRASES = [
    # Direct visual references
    r"as you can see",
    r"you can see",
    r"look at",
    r"looking at",
    r"here you see",
    r"here we see",
    r"on the screen",
    r"on screen",
    r"shown here",
    r"showing",
    r"let me show",
    r"i('ll| will) show",
    r"watch this",
    r"notice",
    r"observe",
    
    # Code/terminal references
    r"this code",
    r"the code",
    r"this function",
    r"this class",
    r"this file",
    r"this script",
    r"the terminal",
    r"the console",
    r"the output",
    r"the error",
    r"the log",
    r"run this",
    r"execute",
    r"the command",
    
    # UI/diagram references
    r"this diagram",
    r"the diagram",
    r"this architecture",
    r"the flow",
    r"this chart",
    r"the interface",
    r"the ui",
    r"the screen",
    r"this page",
    r"the dashboard",
    r"click",
    r"button",
    
    # File/config references
    r"this config",
    r"the configuration",
    r"this json",
    r"this yaml",
    r"the file",
    r"open",
    r"edit",
    
    # French equivalents
    r"comme vous (pouvez |)voir",
    r"vous voyez",
    r"regardez",
    r"ici on voit",
    r"voici",
    r"montrer",
    r"je (vais |)montre",
    r"ce code",
    r"cette fonction",
    r"le terminal",
    r"la console",
    r"le fichier",
    r"l'écran",
    r"ce diagramme",
    r"l'interface",
    r"cliquez",
]

# Compile patterns for efficiency
VISUAL_CUE_PATTERNS = [re.compile(phrase, re.IGNORECASE) for phrase in VISUAL_CUE_PHRASES]


def identify_visual_moments(transcript_segments: List[Dict[str, Any]], 
                           min_gap_seconds: float = 3.0) -> List[Dict[str, Any]]:
    """
    Analyze transcript segments to identify moments where visual content is likely shown.
    
    Args:
        transcript_segments: List of transcript segments with 'start', 'end', 'text' keys
        min_gap_seconds: Minimum gap between captures to avoid duplicates
    
    Returns:
        List of moments to capture with timestamp and context
    """
    visual_moments = []
    last_capture_time = -min_gap_seconds  # Allow first capture
    
    for segment in transcript_segments:
        text = segment.get("text", "")
        start_time = segment.get("start", 0)
        end_time = segment.get("end", start_time + 1)
        
        # Check each visual cue pattern
        for pattern in VISUAL_CUE_PATTERNS:
            match = pattern.search(text)
            if match:
                # Avoid capturing too frequently
                if start_time - last_capture_time >= min_gap_seconds:
                    visual_moments.append({
                        "timestamp": start_time + 0.5,  # Capture slightly after the cue
                        "trigger": match.group(0),
                        "context": text,
                        "segment_start": start_time,
                        "segment_end": end_time
                    })
                    last_capture_time = start_time
                break  # Only one capture per segment
    
    # Also add periodic captures for long gaps (every 30 seconds if no visual cues)
    if transcript_segments:
        video_duration = max(s.get("end", 0) for s in transcript_segments)
        current_time = 10.0  # Start at 10 seconds
        
        while current_time < video_duration:
            # Check if there's already a capture nearby
            nearby = any(abs(m["timestamp"] - current_time) < 15 for m in visual_moments)
            if not nearby:
                # Find context for this timestamp
                context = ""
                for segment in transcript_segments:
                    if segment.get("start", 0) <= current_time <= segment.get("end", 0):
                        context = segment.get("text", "")
                        break
                
                visual_moments.append({
                    "timestamp": current_time,
                    "trigger": "periodic_capture",
                    "context": context,
                    "segment_start": current_time,
                    "segment_end": current_time + 1
                })
            current_time += 30.0
    
    # Sort by timestamp
    visual_moments.sort(key=lambda x: x["timestamp"])
    
    return visual_moments


def extract_frames(video_path: str, 
                  moments: List[Dict[str, Any]], 
                  output_dir: str,
                  max_frames: int = 20) -> List[FrameCapture]:
    """
    Extract frames from video at specified moments.
    
    Args:
        video_path: Path to video file
        moments: List of moments with 'timestamp' key
        output_dir: Directory to save extracted frames
        max_frames: Maximum number of frames to extract
    
    Returns:
        List of FrameCapture objects
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Limit number of frames
    moments_to_capture = moments[:max_frames]
    
    captures = []
    
    for i, moment in enumerate(moments_to_capture):
        timestamp = moment["timestamp"]
        output_path = os.path.join(output_dir, f"frame_{i:03d}_{timestamp:.1f}s.jpg")
        
        # Use FFmpeg to extract frame
        ffmpeg = find_ffmpeg()
        cmd = [
            ffmpeg,
            "-ss", str(timestamp),
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",  # High quality JPEG
            "-y",  # Overwrite
            output_path
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0 and os.path.exists(output_path):
                captures.append(FrameCapture(
                    timestamp=timestamp,
                    frame_path=output_path,
                    trigger=moment.get("trigger", "unknown"),
                    context=moment.get("context", "")
                ))
                print(f"[FRAME] Captured frame at {timestamp:.1f}s - trigger: {moment.get('trigger', 'unknown')}")
            else:
                print(f"[FRAME] Failed to capture frame at {timestamp:.1f}s")
                
        except subprocess.TimeoutExpired:
            print(f"[FRAME] Timeout capturing frame at {timestamp:.1f}s")
        except Exception as e:
            print(f"[FRAME] Error capturing frame at {timestamp:.1f}s: {e}")
    
    print(f"[FRAME] Captured {len(captures)} frames from {len(moments_to_capture)} moments")
    return captures


def frame_to_base64(frame_path: str) -> str:
    """Convert frame image to base64 for API calls."""
    with open(frame_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def cleanup_frames(captures: List[FrameCapture]):
    """Remove extracted frame files."""
    for capture in captures:
        try:
            if os.path.exists(capture.frame_path):
                os.remove(capture.frame_path)
        except Exception as e:
            print(f"[FRAME] Error cleaning up {capture.frame_path}: {e}")
