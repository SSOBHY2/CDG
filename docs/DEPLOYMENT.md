# Deployment Guide

## Local Development

### Quick Start

```bash
# 1. Clone repository
git clone https://github.com/yourusername/video-to-docs.git
cd video-to-docs

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
.\venv\Scripts\Activate.ps1  # Windows

# 3. Install dependencies
pip install torch==2.6.0+cu124 torchaudio==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124
cd backend
pip install -r requirements.txt

# 4. Configure environment
cp env_template.txt .env
# Edit .env with your API key

# 5. Run server
python main.py
```

Server will be available at `http://localhost:8000`

---

## Production Deployment

### Docker Deployment (Recommended)

#### Dockerfile

```dockerfile
# Base image with CUDA support
FROM nvidia/cuda:12.4.0-runtime-ubuntu22.04

# Install Python and FFmpeg
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3.11-venv \
    python3-pip \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for caching
COPY backend/requirements.txt .
RUN pip3 install --no-cache-dir torch==2.6.0+cu124 torchaudio==2.6.0+cu124 \
    --index-url https://download.pytorch.org/whl/cu124
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy application
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Create directories
RUN mkdir -p /app/backend/uploads /app/backend/outputs

# Environment variables
ENV PYTHONUNBUFFERED=1

# Expose port
EXPOSE 8000

# Run server
WORKDIR /app/backend
CMD ["python3", "main.py"]
```

#### docker-compose.yml

```yaml
version: '3.8'

services:
  video-to-docs:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
      - LLM_MODEL=${LLM_MODEL:-google/gemini-flash-1.5}
    volumes:
      - ./uploads:/app/backend/uploads
      - ./outputs:/app/backend/outputs
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    restart: unless-stopped
```

#### Running with Docker

```bash
# Build image
docker-compose build

# Start service
docker-compose up -d

# View logs
docker-compose logs -f

# Stop service
docker-compose down
```

---

### Cloud Deployment Options

#### AWS EC2 with GPU

**Recommended Instance:** `g4dn.xlarge` (4 vCPU, 16 GB RAM, T4 GPU)

```bash
# 1. Launch EC2 instance with Deep Learning AMI
# 2. SSH into instance

# 3. Clone and setup
git clone https://github.com/yourusername/video-to-docs.git
cd video-to-docs

# 4. Install dependencies (CUDA pre-installed on DL AMI)
pip install -r backend/requirements.txt

# 5. Configure
cp backend/env_template.txt backend/.env
nano backend/.env

# 6. Run with systemd (see below)
```

#### Google Cloud Platform

**Recommended:** Compute Engine with NVIDIA T4

```bash
# Create VM with GPU
gcloud compute instances create video-to-docs \
  --zone=us-central1-a \
  --machine-type=n1-standard-4 \
  --accelerator=type=nvidia-tesla-t4,count=1 \
  --image-family=pytorch-latest-gpu \
  --image-project=deeplearning-platform-release \
  --maintenance-policy=TERMINATE \
  --boot-disk-size=100GB
```

#### Azure

**Recommended:** NC4as T4 v3 (4 vCPU, 28 GB RAM, T4 GPU)

---

### Systemd Service (Linux)

Create `/etc/systemd/system/video-to-docs.service`:

```ini
[Unit]
Description=Video to Documentation Service
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/video-to-docs/backend
Environment="PATH=/home/ubuntu/video-to-docs/venv/bin"
ExecStart=/home/ubuntu/video-to-docs/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable video-to-docs
sudo systemctl start video-to-docs

# Check status
sudo systemctl status video-to-docs

# View logs
sudo journalctl -u video-to-docs -f
```

---

### Nginx Reverse Proxy

```nginx
server {
    listen 80;
    server_name video-to-docs.yourdomain.com;

    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name video-to-docs.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/video-to-docs.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/video-to-docs.yourdomain.com/privkey.pem;

    # Upload size limit
    client_max_body_size 500M;

    # Timeouts for long processing
    proxy_read_timeout 3600s;
    proxy_connect_timeout 60s;
    proxy_send_timeout 3600s;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENROUTER_API_KEY` | Yes | - | OpenRouter API key |
| `LLM_MODEL` | No | `google/gemini-flash-1.5` | LLM model to use |

---

### Security Considerations

#### API Key Protection
- Never commit `.env` file
- Use secrets management in production (AWS Secrets Manager, HashiCorp Vault)

#### File Upload Security
- Validate file types
- Limit file sizes
- Scan uploads for malware (optional)

#### Network Security
- Use HTTPS in production
- Implement rate limiting
- Consider authentication for multi-user deployments

#### Resource Limits
- Set memory limits for containers
- Implement job queues for high traffic
- Monitor GPU utilization

---

### Monitoring

#### Health Check Endpoint

Add to `main.py`:

```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "gpu_available": torch.cuda.is_available(),
        "active_jobs": len([j for j in processing_jobs.values() if j["status"] == "processing"])
    }
```

#### Prometheus Metrics (Optional)

```python
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
```

#### Logging

Configure structured logging:

```python
import logging
import json

class JSONFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module
        })

handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logging.root.addHandler(handler)
```

---

### Scaling

#### Horizontal Scaling

For high traffic, consider:

1. **Load Balancer** - Distribute requests across multiple instances
2. **Job Queue** - Redis/Celery for async processing
3. **Shared Storage** - S3/GCS for uploads and outputs

#### Architecture for Scale

```
                    ┌─────────────────┐
                    │  Load Balancer  │
                    └────────┬────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
    ┌─────────┐        ┌─────────┐        ┌─────────┐
    │ API #1  │        │ API #2  │        │ API #3  │
    └────┬────┘        └────┬────┘        └────┬────┘
         │                   │                   │
         └───────────────────┼───────────────────┘
                             │
                    ┌────────▼────────┐
                    │   Job Queue     │
                    │   (Redis)       │
                    └────────┬────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
    ┌─────────┐        ┌─────────┐        ┌─────────┐
    │Worker #1│        │Worker #2│        │Worker #3│
    │  (GPU)  │        │  (GPU)  │        │  (GPU)  │
    └─────────┘        └─────────┘        └─────────┘
```

---

### Cost Optimization

#### GPU Instance Scheduling
- Use spot/preemptible instances for non-critical workloads
- Scale down during off-hours

#### Model Selection
- Use `small` Whisper model for faster, cheaper processing
- Consider CPU-only for low-volume deployments

#### API Costs
- Monitor OpenRouter usage
- Implement caching for repeated analyses
- Set budget alerts
