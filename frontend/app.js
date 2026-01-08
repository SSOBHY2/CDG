class VideoToDocsApp {
    constructor() {
        this.currentJobId = null;
        this.pollInterval = null;
        
        this.uploadSection = document.getElementById('upload-section');
        this.processingSection = document.getElementById('processing-section');
        this.resultSection = document.getElementById('result-section');
        
        this.uploadZone = document.getElementById('upload-zone');
        this.fileInput = document.getElementById('file-input');
        this.progressFill = document.getElementById('progress-fill');
        this.progressPercent = document.getElementById('progress-percent');
        this.currentStep = document.getElementById('current-step');
        this.previewContent = document.getElementById('preview-content');
        this.downloadBtn = document.getElementById('download-btn');
        this.newUploadBtn = document.getElementById('new-upload-btn');
        this.togglePreviewBtn = document.getElementById('toggle-preview');
        
        this.stages = document.querySelectorAll('.stage');
        
        this.init();
    }
    
    init() {
        // Upload zone click
        this.uploadZone.addEventListener('click', () => this.fileInput.click());
        
        // File input change
        this.fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.handleFile(e.target.files[0]);
            }
        });
        
        // Drag and drop
        this.uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            this.uploadZone.classList.add('dragover');
        });
        
        this.uploadZone.addEventListener('dragleave', () => {
            this.uploadZone.classList.remove('dragover');
        });
        
        this.uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            this.uploadZone.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                this.handleFile(e.dataTransfer.files[0]);
            }
        });
        
        // Buttons
        this.downloadBtn.addEventListener('click', () => this.downloadResult());
        this.newUploadBtn.addEventListener('click', () => this.reset());
        this.togglePreviewBtn.addEventListener('click', () => this.togglePreview());
    }
    
    async handleFile(file) {
        const validExtensions = ['.mp4', '.mov', '.mkv', '.avi', '.webm', '.m4v'];
        const ext = '.' + file.name.split('.').pop().toLowerCase();
        
        if (!validExtensions.includes(ext)) {
            alert(`Invalid file type. Supported formats: ${validExtensions.join(', ')}`);
            return;
        }
        
        // Show processing section
        this.showSection('processing');
        this.updateProgress(5, 'Uploading video...');
        
        try {
            const formData = new FormData();
            formData.append('video', file);
            
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Upload failed');
            }
            
            const data = await response.json();
            this.currentJobId = data.job_id;
            
            // Start polling for status
            this.startPolling();
            
        } catch (error) {
            console.error('Upload error:', error);
            alert(`Error: ${error.message}`);
            this.reset();
        }
    }
    
    startPolling() {
        this.pollInterval = setInterval(() => this.checkStatus(), 2000);
    }
    
    stopPolling() {
        if (this.pollInterval) {
            clearInterval(this.pollInterval);
            this.pollInterval = null;
        }
    }
    
    async checkStatus() {
        if (!this.currentJobId) return;
        
        try {
            const response = await fetch(`/api/status/${this.currentJobId}`);
            
            if (!response.ok) {
                throw new Error('Failed to get status');
            }
            
            const data = await response.json();
            
            this.updateProgress(data.progress, data.current_step);
            this.updateStages(data.progress);
            
            if (data.status === 'completed') {
                this.stopPolling();
                await this.loadResult();
                this.showSection('result');
            } else if (data.status === 'error') {
                this.stopPolling();
                alert(`Error: ${data.error}`);
                this.reset();
            }
            
        } catch (error) {
            console.error('Status check error:', error);
        }
    }
    
    updateProgress(percent, step) {
        this.progressFill.style.width = `${percent}%`;
        this.progressPercent.textContent = `${percent}%`;
        this.currentStep.textContent = step;
    }
    
    updateStages(progress) {
        const stageThresholds = [
            { stage: 1, min: 10, max: 25 },   // Audio extraction
            { stage: 2, min: 25, max: 40 },   // Transcription
            { stage: 3, min: 40, max: 60 },   // Translation
            { stage: 4, min: 60, max: 80 },   // Architecture
            { stage: 5, min: 80, max: 100 }   // Documentation
        ];
        
        this.stages.forEach(stageEl => {
            const stageNum = parseInt(stageEl.dataset.stage);
            const threshold = stageThresholds.find(t => t.stage === stageNum);
            
            stageEl.classList.remove('active', 'completed');
            
            if (progress >= threshold.max) {
                stageEl.classList.add('completed');
            } else if (progress >= threshold.min) {
                stageEl.classList.add('active');
            }
        });
    }
    
    async loadResult() {
        try {
            const response = await fetch(`/api/result/${this.currentJobId}`);
            
            if (!response.ok) {
                throw new Error('Failed to load result');
            }
            
            const data = await response.json();
            this.renderPreview(data.content);
            
        } catch (error) {
            console.error('Load result error:', error);
            this.previewContent.textContent = 'Failed to load preview';
        }
    }
    
    renderPreview(markdown) {
        // Simple markdown rendering
        let html = markdown
            .replace(/^### (.*$)/gm, '<h3>$1</h3>')
            .replace(/^## (.*$)/gm, '<h2>$1</h2>')
            .replace(/^# (.*$)/gm, '<h1>$1</h1>')
            .replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
            .replace(/\*([^*]+)\*/g, '<em>$1</em>')
            .replace(/^\- (.*$)/gm, '• $1')
            .replace(/\n\n/g, '</p><p>')
            .replace(/\n/g, '<br>');
        
        this.previewContent.innerHTML = `<p>${html}</p>`;
    }
    
    async downloadResult() {
        if (!this.currentJobId) return;
        
        try {
            const response = await fetch(`/api/download/${this.currentJobId}`);
            
            if (!response.ok) {
                throw new Error('Download failed');
            }
            
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `documentation_${this.currentJobId.slice(0, 8)}.md`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
        } catch (error) {
            console.error('Download error:', error);
            alert(`Download failed: ${error.message}`);
        }
    }
    
    togglePreview() {
        const isExpanded = this.previewContent.classList.toggle('expanded');
        this.togglePreviewBtn.querySelector('span').textContent = isExpanded ? 'Collapse' : 'Expand';
    }
    
    showSection(section) {
        this.uploadSection.classList.remove('active');
        this.processingSection.classList.remove('active');
        this.resultSection.classList.remove('active');
        
        switch (section) {
            case 'upload':
                this.uploadSection.classList.add('active');
                break;
            case 'processing':
                this.processingSection.classList.add('active');
                break;
            case 'result':
                this.resultSection.classList.add('active');
                break;
        }
    }
    
    reset() {
        this.stopPolling();
        this.currentJobId = null;
        this.fileInput.value = '';
        this.updateProgress(0, 'Initializing...');
        this.stages.forEach(s => s.classList.remove('active', 'completed'));
        this.previewContent.innerHTML = '';
        this.previewContent.classList.remove('expanded');
        this.togglePreviewBtn.querySelector('span').textContent = 'Expand';
        this.showSection('upload');
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new VideoToDocsApp();
});
