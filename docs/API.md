# API Documentation

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, no authentication is required for local deployment.

---

## Endpoints

### Upload Video

Start processing a video file.

**Endpoint:** `POST /api/upload`

**Content-Type:** `multipart/form-data`

**Request Body:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `video` | File | Yes | Video file to process |

**Supported Formats:**
- `.mp4`
- `.mov`
- `.mkv`
- `.avi`
- `.webm`
- `.m4v`

**Maximum File Size:** 500 MB

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing_started"
}
```

**Example (cURL):**
```bash
curl -X POST "http://localhost:8000/api/upload" \
  -F "video=@/path/to/video.mp4"
```

**Example (Python):**
```python
import requests

with open('video.mp4', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/api/upload',
        files={'video': f}
    )
    
job_id = response.json()['job_id']
print(f"Job started: {job_id}")
```

**Example (JavaScript):**
```javascript
const formData = new FormData();
formData.append('video', fileInput.files[0]);

const response = await fetch('/api/upload', {
  method: 'POST',
  body: formData
});

const { job_id } = await response.json();
console.log(`Job started: ${job_id}`);
```

**Error Responses:**

| Status | Description |
|--------|-------------|
| 400 | Invalid file type |
| 413 | File too large |
| 500 | Server error |

---

### Get Job Status

Check the current status of a processing job.

**Endpoint:** `GET /api/status/{job_id}`

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `job_id` | string | UUID of the processing job |

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "progress": 65,
  "current_step": "Stage 3/5: Analyzing issues and inefficiencies...",
  "error": null,
  "preview": null
}
```

**Status Values:**

| Status | Description |
|--------|-------------|
| `uploaded` | File received, processing not started |
| `processing` | Pipeline actively running |
| `completed` | Documentation ready for download |
| `error` | Processing failed |

**Progress Steps:**

| Progress | Step |
|----------|------|
| 5% | Extracting audio from video |
| 10% | Transcribing French audio |
| 15% | Identifying key visual moments |
| 18% | Extracting key frames |
| 22% | Analyzing frames with AI vision |
| 30% | Preparing combined context |
| 35% | Stage 1/5: Translating and extracting |
| 50% | Stage 2/5: Understanding architecture |
| 65% | Stage 3/5: Analyzing issues |
| 80% | Stage 4/5: Generating solutions |
| 90% | Stage 5/5: Creating final documentation |
| 95% | Saving documentation |
| 100% | Documentation ready! |

**Example (cURL):**
```bash
curl "http://localhost:8000/api/status/550e8400-e29b-41d4-a716-446655440000"
```

**Example (Polling):**
```javascript
async function pollStatus(jobId) {
  while (true) {
    const response = await fetch(`/api/status/${jobId}`);
    const data = await response.json();
    
    console.log(`${data.progress}%: ${data.current_step}`);
    
    if (data.status === 'completed') {
      return data;
    }
    
    if (data.status === 'error') {
      throw new Error(data.error);
    }
    
    await new Promise(r => setTimeout(r, 2000)); // Poll every 2s
  }
}
```

**Error Responses:**

| Status | Description |
|--------|-------------|
| 404 | Job not found |

---

### Download Result

Download the generated Markdown documentation.

**Endpoint:** `GET /api/download/{job_id}`

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `job_id` | string | UUID of the completed job |

**Response:**
- **Content-Type:** `text/markdown`
- **Content-Disposition:** `attachment; filename="documentation_{job_id}.md"`

**Example (cURL):**
```bash
curl "http://localhost:8000/api/download/550e8400-e29b-41d4-a716-446655440000" \
  -o documentation.md
```

**Example (Browser):**
```javascript
// Trigger download
window.location.href = `/api/download/${jobId}`;
```

**Error Responses:**

| Status | Description |
|--------|-------------|
| 400 | Processing not complete |
| 404 | Job not found / File not found |

---

### Get Full Result

Get the complete documentation content as JSON.

**Endpoint:** `GET /api/result/{job_id}`

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `job_id` | string | UUID of the completed job |

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "content": "# System Analysis\n\n## Executive Summary\n..."
}
```

**Example (Python):**
```python
import requests

response = requests.get(f'http://localhost:8000/api/result/{job_id}')
data = response.json()

# Save to file
with open('documentation.md', 'w') as f:
    f.write(data['content'])
```

**Error Responses:**

| Status | Description |
|--------|-------------|
| 400 | Processing not complete |
| 404 | Job not found |

---

## Error Response Format

All error responses follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

---

## Rate Limits

Currently no rate limits are enforced for local deployment.

For production deployment, consider implementing:
- Request rate limiting
- Concurrent job limits
- File size limits per user

---

## Webhook Support (Future)

*Not yet implemented*

Planned webhook support for job completion notifications:

```json
POST https://your-server.com/webhook
Content-Type: application/json

{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "download_url": "http://localhost:8000/api/download/550e8400..."
}
```

---

## SDK Examples

### Python SDK (Conceptual)

```python
from video_to_docs import Client

client = Client(base_url="http://localhost:8000")

# Upload and wait for completion
result = client.process_video("video.mp4", wait=True)

# Save result
result.save_markdown("documentation.md")
```

### JavaScript/Node.js (Conceptual)

```javascript
import { VideoToDocsClient } from 'video-to-docs';

const client = new VideoToDocsClient('http://localhost:8000');

// Upload with progress callback
const result = await client.processVideo('video.mp4', {
  onProgress: (progress, step) => {
    console.log(`${progress}%: ${step}`);
  }
});

// Get markdown content
console.log(result.markdown);
```
