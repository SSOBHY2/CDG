import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
    # Valid OpenRouter models: google/gemini-flash-1.5, meta-llama/llama-3.1-8b-instruct:free
    LLM_MODEL = os.getenv("LLM_MODEL", "google/gemini-flash-1.5")
    
    UPLOAD_DIR = "uploads"
    OUTPUT_DIR = "outputs"
    
    MAX_FILE_SIZE_MB = 500
    ALLOWED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
    
    # Use "small" for 4GB VRAM, "medium" for 6GB+, "large-v3" for 8GB+
    WHISPER_MODEL = "small"
    WHISPER_DEVICE = "cuda"  # or "cpu"
    WHISPER_COMPUTE_TYPE = "int8"  # int8 uses less VRAM than float16
    WHISPER_BATCH_SIZE = 4  # Lower for less VRAM usage

config = Config()
