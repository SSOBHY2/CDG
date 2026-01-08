# Contributing to Video-to-Documentation AI Pipeline

First off, thank you for considering contributing to this project! 🎉

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [How Can I Contribute?](#how-can-i-contribute)
- [Development Setup](#development-setup)
- [Pull Request Process](#pull-request-process)
- [Style Guidelines](#style-guidelines)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Features](#suggesting-features)

## Code of Conduct

This project and everyone participating in it is governed by our commitment to providing a welcoming and inclusive environment. Please be respectful and constructive in all interactions.

## How Can I Contribute?

### 🐛 Reporting Bugs

Before creating a bug report, please check existing issues to avoid duplicates.

**When reporting a bug, include:**
- A clear, descriptive title
- Steps to reproduce the issue
- Expected behavior vs actual behavior
- Your environment (OS, Python version, GPU, etc.)
- Relevant logs or error messages
- Screenshots if applicable

### 💡 Suggesting Features

Feature suggestions are welcome! Please:
- Check if the feature has already been suggested
- Provide a clear description of the feature
- Explain why this feature would be useful
- Consider how it fits with the project's goals

### 🔧 Code Contributions

1. Look for issues labeled `good first issue` or `help wanted`
2. Comment on the issue to express interest
3. Fork and create a feature branch
4. Make your changes
5. Submit a pull request

## Development Setup

### Prerequisites

- Python 3.11
- FFmpeg
- NVIDIA GPU with CUDA (optional but recommended)
- Git

### Setup Steps

```bash
# 1. Fork and clone
git clone https://github.com/YOUR_USERNAME/video-to-docs.git
cd video-to-docs

# 2. Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/macOS

# 3. Install dependencies
pip install torch==2.6.0+cu124 torchaudio==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124
cd backend
pip install -r requirements.txt

# 4. Set up environment
cp env_template.txt .env
# Edit .env with your API key

# 5. Run the server
python main.py
```

### Project Structure

```
video-to-docs/
├── backend/           # Python backend
│   ├── main.py        # FastAPI application
│   ├── config.py      # Configuration
│   ├── llm_pipeline.py # LLM processing stages
│   └── ...
├── frontend/          # Web interface
└── docs/              # Documentation
```

## Pull Request Process

### Before Submitting

1. **Test your changes** - Ensure the application still works
2. **Follow style guidelines** - See below
3. **Update documentation** - If you've changed functionality
4. **Write meaningful commits** - Clear, descriptive messages

### PR Checklist

- [ ] My code follows the project's style guidelines
- [ ] I have tested my changes locally
- [ ] I have updated documentation as needed
- [ ] My commits have clear, descriptive messages
- [ ] I have added comments for complex logic

### PR Title Format

```
type(scope): brief description

Examples:
feat(pipeline): add support for Spanish transcription
fix(ffmpeg): handle paths with spaces on Windows
docs(readme): update installation instructions
refactor(llm): simplify chunking logic
```

**Types:**
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation only
- `style` - Code style (formatting, no logic change)
- `refactor` - Code refactoring
- `perf` - Performance improvement
- `test` - Adding tests
- `chore` - Maintenance tasks

## Style Guidelines

### Python

- Follow PEP 8
- Use type hints where practical
- Maximum line length: 100 characters
- Use descriptive variable names
- Add docstrings to functions and classes

```python
# Good
async def process_video(job_id: str) -> Dict[str, Any]:
    """
    Process a video through the complete pipeline.
    
    Args:
        job_id: Unique identifier for the processing job
        
    Returns:
        Dictionary containing processing results
    """
    pass

# Avoid
async def proc(id):
    pass
```

### JavaScript

- Use modern ES6+ syntax
- Use `const` and `let`, avoid `var`
- Use meaningful variable names
- Add comments for complex logic

### Commit Messages

- Use present tense ("Add feature" not "Added feature")
- Use imperative mood ("Move cursor to..." not "Moves cursor to...")
- First line max 72 characters
- Reference issues when relevant: `Fixes #123`

```
feat(visual): add support for diagram detection

- Implement pattern matching for flowcharts
- Add ASCII recreation for simple diagrams
- Update visual_analyzer.py with new detection logic

Fixes #42
```

## Areas for Contribution

### High Priority
- [ ] Add support for more languages (Spanish, German, etc.)
- [ ] Improve code extraction accuracy from frames
- [ ] Add unit tests
- [ ] Docker containerization
- [ ] Rate limiting and queue management

### Medium Priority
- [ ] Support for longer videos (chunked processing)
- [ ] Custom output templates
- [ ] Export to other formats (PDF, DOCX)
- [ ] Caching for repeated analysis

### Nice to Have
- [ ] Real-time progress streaming (WebSocket)
- [ ] Batch processing multiple videos
- [ ] Integration with cloud storage (S3, GCS)
- [ ] Custom LLM model selection

## Questions?

Feel free to:
- Open an issue with the `question` label
- Start a discussion in GitHub Discussions
- Reach out to maintainers

---

Thank you for contributing! 🚀
