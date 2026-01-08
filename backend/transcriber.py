# MUST be first - fixes PyTorch 2.6+ weights_only issue
import torch_fix  # noqa: F401

import os
import shutil
from pathlib import Path

# Add FFmpeg to PATH before importing whisperx
def _add_ffmpeg_to_path():
    """Find and add FFmpeg to PATH for whisperx."""
    if shutil.which("ffmpeg"):
        return  # Already in PATH
    
    # Check WinGet installation path
    winget_path = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    if winget_path.exists():
        for ffmpeg_dir in winget_path.glob("Gyan.FFmpeg*"):
            for bin_path in ffmpeg_dir.rglob("bin"):
                if (bin_path / "ffmpeg.exe").exists():
                    os.environ["PATH"] = str(bin_path) + os.pathsep + os.environ.get("PATH", "")
                    print(f"[FFmpeg] Added to PATH: {bin_path}")
                    return

_add_ffmpeg_to_path()

import torch
from typing import Dict, List, Any
import whisperx
from config import config


class Transcriber:
    def __init__(self):
        self.device = config.WHISPER_DEVICE if torch.cuda.is_available() else "cpu"
        self.compute_type = config.WHISPER_COMPUTE_TYPE if self.device == "cuda" else "int8"
        self.model = None
        self.align_model = None
        self.diarize_model = None
    
    def load_models(self):
        """Load WhisperX models."""
        if self.model is None:
            self.model = whisperx.load_model(
                config.WHISPER_MODEL,
                self.device,
                compute_type=self.compute_type
            )
    
    def transcribe(self, audio_path: str, language: str = "fr") -> Dict[str, Any]:
        """
        Transcribe audio file.
        Returns transcript with word-level timestamps.
        """
        self.load_models()
        
        audio = whisperx.load_audio(audio_path)
        
        batch_size = getattr(config, 'WHISPER_BATCH_SIZE', 8)
        result = self.model.transcribe(
            audio,
            language=language,
            batch_size=batch_size
        )
        
        model_a, metadata = whisperx.load_align_model(
            language_code=language,
            device=self.device
        )
        result = whisperx.align(
            result["segments"],
            model_a,
            metadata,
            audio,
            self.device,
            return_char_alignments=False
        )
        
        return result
    
    def diarize(self, audio_path: str, transcript: Dict[str, Any], hf_token: str = None) -> Dict[str, Any]:
        """
        Add speaker diarization to transcript.
        Requires HuggingFace token for pyannote.
        """
        if hf_token:
            diarize_model = whisperx.DiarizationPipeline(
                use_auth_token=hf_token,
                device=self.device
            )
            
            diarize_segments = diarize_model(audio_path)
            
            result = whisperx.assign_word_speakers(diarize_segments, transcript)
            return result
        
        return transcript
    
    def format_transcript(self, result: Dict[str, Any]) -> str:
        """Format transcript as readable text with timestamps."""
        lines = []
        
        for segment in result.get("segments", []):
            start = segment.get("start", 0)
            end = segment.get("end", 0)
            text = segment.get("text", "").strip()
            speaker = segment.get("speaker", "")
            
            timestamp = f"[{self._format_time(start)} - {self._format_time(end)}]"
            
            if speaker:
                lines.append(f"{timestamp} {speaker}: {text}")
            else:
                lines.append(f"{timestamp} {text}")
        
        return "\n".join(lines)
    
    def _format_time(self, seconds: float) -> str:
        """Format seconds as MM:SS."""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes:02d}:{secs:02d}"


transcriber = Transcriber()
