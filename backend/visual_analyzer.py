"""
Visual analysis module - analyzes video frames using Gemini's vision capabilities.
Extracts code, diagrams, text, and other visual information from frames.
"""

import httpx
import asyncio
from typing import List, Dict, Any
from frame_extractor import FrameCapture, frame_to_base64
from config import config


class VisualAnalyzer:
    """Analyzes video frames using Gemini's vision capabilities."""
    
    def __init__(self):
        self.api_key = config.OPENROUTER_API_KEY
        self.base_url = config.OPENROUTER_BASE_URL
        self.model = config.LLM_MODEL
    
    async def analyze_frame(self, capture: FrameCapture) -> Dict[str, Any]:
        """
        Analyze a single frame for visual content.
        
        Returns dict with:
        - timestamp: When this frame was captured
        - trigger: What triggered the capture
        - audio_context: What was being said
        - visual_content: Extracted visual information
        """
        
        # Convert frame to base64
        try:
            image_base64 = frame_to_base64(capture.frame_path)
        except Exception as e:
            print(f"[VISUAL] Error reading frame at {capture.timestamp:.1f}s: {e}")
            return {
                "timestamp": capture.timestamp,
                "trigger": capture.trigger,
                "audio_context": capture.context,
                "visual_content": "[Frame could not be read]",
                "error": str(e)
            }
        
        system_prompt = """You are an expert technical analyst examining a video frame from a technical tutorial or presentation.

Your task is to extract ALL useful information visible in this frame:

1. **Code**: If there's any code visible, extract it EXACTLY as shown. Include:
   - The programming language
   - Complete code snippets (preserve formatting)
   - File names if visible
   - Line numbers if visible

2. **Terminal/Console**: If there's terminal output:
   - Commands being run
   - Output/results
   - Error messages
   - File paths

3. **Diagrams/Architecture**: If there are diagrams:
   - Describe the diagram type (flowchart, architecture, UML, etc.)
   - List all components/nodes visible
   - Describe connections/relationships
   - Recreate as ASCII if possible

4. **UI/Interface**: If showing a user interface:
   - Describe what's being shown
   - Note any important elements (buttons, forms, data)
   - Current state of the interface

5. **Text/Slides**: If there's presentation content:
   - Extract all text exactly
   - Note any bullet points, headers
   - Describe any images or graphics

6. **Other**: Any other relevant visual information

Format your response as:

## FRAME ANALYSIS (Timestamp: {timestamp}s)

### Code Visible
```[language]
[exact code if present, or "No code visible"]
```

### Terminal/Console
```
[terminal content if present, or "No terminal visible"]
```

### Diagrams/Visual Elements
[Description and ASCII recreation if applicable]

### UI/Interface Elements
[Description if applicable]

### Text/Slides
[Extracted text if applicable]

### Key Visual Information
[Summary of most important visual elements for understanding the content]
"""
        
        user_content = f"""Analyze this frame captured at {capture.timestamp:.1f} seconds into the video.

Audio context (what was being said): "{capture.context}"
Capture trigger: {capture.trigger}

Extract all visible technical information - code, terminal output, diagrams, text, etc."""

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "HTTP-Referer": "https://video-to-docs.local",
                        "X-Title": "Video to Documentation - Visual Analysis"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": user_content},
                                    {
                                        "type": "image_url",
                                        "image_url": {
                                            "url": f"data:image/jpeg;base64,{image_base64}"
                                        }
                                    }
                                ]
                            }
                        ],
                        "temperature": 0.2,
                        "max_tokens": 4000
                    }
                )
                
                if response.status_code != 200:
                    error_body = response.text
                    print(f"[VISUAL] API error for frame at {capture.timestamp:.1f}s: {response.status_code}")
                    print(f"[VISUAL] Response: {error_body[:500]}")
                    return {
                        "timestamp": capture.timestamp,
                        "trigger": capture.trigger,
                        "audio_context": capture.context,
                        "visual_content": f"[API Error: {response.status_code}]",
                        "error": error_body[:200]
                    }
                
                data = response.json()
                visual_content = data["choices"][0]["message"]["content"]
                
                print(f"[VISUAL] Analyzed frame at {capture.timestamp:.1f}s ({len(visual_content)} chars)")
                
                return {
                    "timestamp": capture.timestamp,
                    "trigger": capture.trigger,
                    "audio_context": capture.context,
                    "visual_content": visual_content
                }
                
        except Exception as e:
            print(f"[VISUAL] Error analyzing frame at {capture.timestamp:.1f}s: {e}")
            return {
                "timestamp": capture.timestamp,
                "trigger": capture.trigger,
                "audio_context": capture.context,
                "visual_content": f"[Analysis failed: {str(e)}]",
                "error": str(e)
            }
    
    async def analyze_frames(self, captures: List[FrameCapture], 
                            max_concurrent: int = 3) -> List[Dict[str, Any]]:
        """
        Analyze multiple frames, with controlled concurrency.
        
        Args:
            captures: List of FrameCapture objects to analyze
            max_concurrent: Maximum concurrent API calls
        
        Returns:
            List of analysis results
        """
        print(f"[VISUAL] Starting analysis of {len(captures)} frames")
        
        results = []
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def analyze_with_semaphore(capture):
            async with semaphore:
                return await self.analyze_frame(capture)
        
        # Run analyses with controlled concurrency
        tasks = [analyze_with_semaphore(capture) for capture in captures]
        results = await asyncio.gather(*tasks)
        
        # Sort by timestamp
        results.sort(key=lambda x: x["timestamp"])
        
        print(f"[VISUAL] Completed analysis of {len(results)} frames")
        return results
    
    def format_visual_context(self, analyses: List[Dict[str, Any]]) -> str:
        """
        Format all frame analyses into a single context string for the LLM pipeline.
        """
        if not analyses:
            return "[No visual content extracted from video frames]"
        
        sections = []
        sections.append("# VISUAL CONTENT EXTRACTED FROM VIDEO FRAMES\n")
        sections.append("The following visual information was extracted from key moments in the video:\n")
        
        for analysis in analyses:
            timestamp = analysis.get("timestamp", 0)
            trigger = analysis.get("trigger", "unknown")
            audio_context = analysis.get("audio_context", "")
            visual_content = analysis.get("visual_content", "")
            
            section = f"""
---
## Frame at {timestamp:.1f}s (Trigger: {trigger})

**Audio context:** "{audio_context[:200]}{'...' if len(audio_context) > 200 else ''}"

{visual_content}
"""
            sections.append(section)
        
        return "\n".join(sections)


# Global instance
visual_analyzer = VisualAnalyzer()
