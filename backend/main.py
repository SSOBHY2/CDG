# MUST be first import - fixes PyTorch 2.6+ weights_only issue
import torch_fix  # noqa: F401

import os
import uuid
import asyncio
from pathlib import Path
from typing import Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
import aiofiles

from config import config
from audio_extractor import extract_audio, get_video_duration
from transcriber import transcriber
from llm_pipeline import llm_pipeline
from frame_extractor import identify_visual_moments, extract_frames, cleanup_frames
from visual_analyzer import visual_analyzer


processing_jobs: Dict[str, Dict[str, Any]] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    yield
    pass


app = FastAPI(
    title="Video to Documentation",
    description="Convert French technical videos to English documentation",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...)
):
    """Upload a video file and start processing."""
    
    file_ext = Path(video.filename).suffix.lower()
    if file_ext not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {config.ALLOWED_EXTENSIONS}"
        )
    
    job_id = str(uuid.uuid4())
    
    video_path = Path(config.UPLOAD_DIR) / f"{job_id}{file_ext}"
    
    async with aiofiles.open(video_path, "wb") as f:
        content = await video.read()
        await f.write(content)
    
    processing_jobs[job_id] = {
        "status": "uploaded",
        "progress": 0,
        "current_step": "File uploaded",
        "video_path": str(video_path),
        "error": None,
        "result": None
    }
    
    background_tasks.add_task(process_video, job_id)
    
    return {"job_id": job_id, "status": "processing_started"}


async def update_job_status(job_id: str, status: str, progress: int, step: str):
    """Update job processing status."""
    if job_id in processing_jobs:
        processing_jobs[job_id].update({
            "status": status,
            "progress": progress,
            "current_step": step
        })


async def process_video(job_id: str):
    """Main video processing pipeline with audio + visual analysis."""
    job = processing_jobs[job_id]
    video_path = job["video_path"]
    frames_dir = str(Path(config.UPLOAD_DIR) / f"{job_id}_frames")
    frame_captures = []
    
    try:
        # Step 1: Extract audio
        await update_job_status(job_id, "processing", 5, "Extracting audio from video...")
        print(f"[{job_id}] Starting audio extraction from: {video_path}")
        
        audio_path = str(Path(config.UPLOAD_DIR) / f"{job_id}.wav")
        await asyncio.to_thread(extract_audio, video_path, audio_path)
        print(f"[{job_id}] Audio extraction complete: {audio_path}")
        
        # Step 2: Transcribe audio
        await update_job_status(job_id, "processing", 10, "Transcribing French audio...")
        
        transcript_result = await asyncio.to_thread(
            transcriber.transcribe,
            audio_path,
            "fr"
        )
        
        formatted_transcript = transcriber.format_transcript(transcript_result)
        segments = transcript_result.get("segments", [])
        print(f"[{job_id}] Transcription complete: {len(segments)} segments")
        
        # Step 3: Identify visual moments from transcript
        await update_job_status(job_id, "processing", 15, "Identifying key visual moments...")
        
        visual_moments = await asyncio.to_thread(
            identify_visual_moments,
            segments,
            5.0  # Minimum 5 seconds between captures
        )
        print(f"[{job_id}] Identified {len(visual_moments)} visual moments")
        
        # Step 4: Extract frames at visual moments
        visual_context = ""
        if visual_moments:
            await update_job_status(job_id, "processing", 18, f"Extracting {min(len(visual_moments), 15)} key frames...")
            
            frame_captures = await asyncio.to_thread(
                extract_frames,
                video_path,
                visual_moments,
                frames_dir,
                max_frames=15  # Limit to 15 frames to manage API costs
            )
            print(f"[{job_id}] Extracted {len(frame_captures)} frames")
            
            # Step 5: Analyze frames with Gemini vision
            if frame_captures:
                await update_job_status(job_id, "processing", 22, f"Analyzing {len(frame_captures)} frames with AI vision...")
                
                frame_analyses = await visual_analyzer.analyze_frames(
                    frame_captures,
                    max_concurrent=2  # Limit concurrent API calls
                )
                
                visual_context = visual_analyzer.format_visual_context(frame_analyses)
                print(f"[{job_id}] Visual analysis complete: {len(visual_context)} chars")
        
        # Step 6: Combine audio + visual context
        combined_context = formatted_transcript
        if visual_context:
            combined_context = f"""# AUDIO TRANSCRIPT
{formatted_transcript}

# VISUAL CONTENT FROM VIDEO FRAMES
{visual_context}
"""
        print(f"[{job_id}] Combined context: {len(combined_context)} chars (audio: {len(formatted_transcript)}, visual: {len(visual_context)})")
        
        # Step 7: Run LLM pipeline with combined context
        await update_job_status(job_id, "processing", 30, "Stage 1/5: Analyzing audio + visual content...")
        
        async def progress_callback(stage: str, message: str):
            progress_map = {
                "stage1": (35, "Stage 1/5: Translating and extracting (audio + visual)..."),
                "stage2": (50, "Stage 2/5: Understanding architecture and workflows..."),
                "stage3": (65, "Stage 3/5: Analyzing issues and inefficiencies..."),
                "stage4": (80, "Stage 4/5: Generating prioritized solutions..."),
                "stage5": (90, "Stage 5/5: Creating final documentation...")
            }
            if stage in progress_map:
                prog, msg = progress_map[stage]
                await update_job_status(job_id, "processing", prog, msg)
        
        pipeline_result = await llm_pipeline.process_full_pipeline(
            combined_context,
            progress_callback
        )
        
        # Step 8: Save results
        await update_job_status(job_id, "processing", 95, "Saving documentation...")
        
        output_path = Path(config.OUTPUT_DIR) / f"{job_id}.md"
        async with aiofiles.open(output_path, "w", encoding="utf-8") as f:
            await f.write(pipeline_result["final_output"])
        
        processing_jobs[job_id].update({
            "status": "completed",
            "progress": 100,
            "current_step": "Documentation ready!",
            "result": {
                "markdown_path": str(output_path),
                "preview": pipeline_result["final_output"][:2000] + "...",
                "frames_analyzed": len(frame_captures),
                "visual_moments_found": len(visual_moments) if visual_moments else 0
            }
        })
        
        # Cleanup
        try:
            os.remove(video_path)
            os.remove(audio_path)
            if frame_captures:
                cleanup_frames(frame_captures)
            if os.path.exists(frames_dir):
                os.rmdir(frames_dir)
        except Exception as cleanup_err:
            print(f"[{job_id}] Cleanup warning: {cleanup_err}")
            
    except Exception as e:
        import traceback
        print(f"[ERROR] Job {job_id} failed: {e}")
        traceback.print_exc()
        processing_jobs[job_id].update({
            "status": "error",
            "progress": 0,
            "current_step": "Error occurred",
            "error": str(e)
        })
        
        # Cleanup on error
        try:
            if frame_captures:
                cleanup_frames(frame_captures)
        except:
            pass


@app.get("/api/status/{job_id}")
async def get_job_status(job_id: str):
    """Get the current status of a processing job."""
    if job_id not in processing_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = processing_jobs[job_id]
    return {
        "job_id": job_id,
        "status": job["status"],
        "progress": job["progress"],
        "current_step": job["current_step"],
        "error": job["error"],
        "preview": job.get("result", {}).get("preview") if job["status"] == "completed" else None
    }


@app.get("/api/download/{job_id}")
async def download_result(job_id: str):
    """Download the generated Markdown file."""
    if job_id not in processing_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = processing_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Processing not complete")
    
    markdown_path = job["result"]["markdown_path"]
    
    if not os.path.exists(markdown_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        markdown_path,
        media_type="text/markdown",
        filename=f"documentation_{job_id[:8]}.md"
    )


@app.get("/api/result/{job_id}")
async def get_full_result(job_id: str):
    """Get the full generated documentation."""
    if job_id not in processing_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = processing_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Processing not complete")
    
    markdown_path = job["result"]["markdown_path"]
    
    async with aiofiles.open(markdown_path, "r", encoding="utf-8") as f:
        content = await f.read()
    
    return {"job_id": job_id, "content": content}


app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
