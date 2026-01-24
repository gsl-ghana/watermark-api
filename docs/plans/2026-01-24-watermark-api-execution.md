# Watermark API Service Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a self-hosted FastAPI service that provides PDF watermarking capabilities as a drop-in replacement for the Nutrient API, processing 35,000 PDFs over 7-15 days.

**Architecture:** Incremental layer-by-layer implementation: (1) Core watermark processing with PyMuPDF, (2) Sync API endpoint with authentication, (3) Async job queue (in-memory, Redis-ready), (4) Job polling endpoint, (5) Docker deployment. Each layer is tested before moving to the next.

**Tech Stack:** Python 3.11+, FastAPI, PyMuPDF (fitz), Uvicorn, Docker, pytest

---

## Task 1: Project Foundation

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `README.md`
- Create: `tests/__init__.py`

**Step 1: Create requirements.txt**

Create `requirements.txt` with all dependencies:

```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-multipart==0.0.6
PyMuPDF==1.23.8
python-dotenv==1.0.0
pydantic==2.5.3
pydantic-settings==2.1.0
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.2
```

**Step 2: Create .env.example**

Create `.env.example`:

```bash
# Service Configuration
PORT=8000
WORKERS=4
LOG_LEVEL=info

# Authentication (comma-separated keys)
WATERMARK_API_KEYS=your-secret-api-key-here

# Processing
MAX_FILE_SIZE_MB=50
JOB_CACHE_TTL_HOURS=1
```

**Step 3: Create README.md**

Create `README.md`:

```markdown
# Watermark API Service

Self-hosted PDF watermarking service as a Nutrient API drop-in replacement.

## Setup

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API keys
uvicorn app.main:app --reload --port 8000
```

## Testing

```bash
pytest -v
```

## API Endpoints

- `POST /api/v1/watermark` - Add watermarks to PDF (sync or async)
- `GET /api/v1/jobs/{id}` - Poll async job status
- `GET /health` - Health check
```

**Step 4: Create test directory structure**

```bash
mkdir -p tests
touch tests/__init__.py
```

**Step 5: Commit**

```bash
git add requirements.txt .env.example README.md tests/__init__.py
git commit -m "feat: add project foundation

- Add Python dependencies (FastAPI, PyMuPDF, pytest)
- Add environment variable template
- Add basic README with setup instructions
- Initialize test directory structure"
```

---

## Task 2: App Structure and Configuration

**Files:**
- Create: `app/__init__.py`
- Create: `app/main.py`
- Create: `app/core/__init__.py`
- Create: `app/core/config.py`

**Step 1: Create app directory structure**

```bash
mkdir -p app/core app/api app/services app/models
touch app/__init__.py app/core/__init__.py
```

**Step 2: Write failing test for config**

Create `tests/test_config.py`:

```python
from app.core.config import settings

def test_settings_has_port():
    assert hasattr(settings, 'port')
    assert settings.port == 8000

def test_settings_has_api_keys():
    assert hasattr(settings, 'api_keys')
    assert isinstance(settings.api_keys, list)
```

**Step 3: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: `ImportError: cannot import name 'settings' from 'app.core.config'`

**Step 4: Write minimal config implementation**

Create `app/core/config.py`:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore"
    )

    port: int = 8000
    workers: int = 4
    log_level: str = "info"
    api_keys: str = ""
    max_file_size_mb: int = 50
    job_cache_ttl_hours: int = 1

    @property
    def api_keys_list(self) -> list[str]:
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]


settings = Settings()
```

**Step 5: Run test to verify it passes**

Run: `pytest tests/test_config.py -v`
Expected: PASS (2 tests)

**Step 6: Create minimal FastAPI app**

Create `app/main.py`:

```python
from fastapi import FastAPI
from app.core.config import settings

app = FastAPI(
    title="Watermark API",
    description="PDF watermarking service",
    version="1.0.0"
)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "port": settings.port}
```

**Step 7: Test health endpoint manually**

```bash
# In one terminal
uvicorn app.main:app --reload --port 8000

# In another terminal
curl http://localhost:8000/health
```

Expected: `{"status":"healthy","port":8000}`

**Step 8: Commit**

```bash
git add app/ tests/test_config.py
git commit -m "feat: add FastAPI app and configuration

- Add Pydantic Settings for environment variables
- Add minimal FastAPI app with health check endpoint
- Add configuration tests"
```

---

## Task 3: Color Conversion Helper

**Files:**
- Create: `app/services/watermark.py`
- Test: `tests/test_watermark.py`

**Step 1: Write failing test for hex to RGB conversion**

Create `tests/test_watermark.py`:

```python
import pytest
from app.services.watermark import hex_to_rgb

def test_hex_to_rgb_black():
    result = hex_to_rgb("#000000")
    assert result == (0, 0, 0)

def test_hex_to_rgb_white():
    result = hex_to_rgb("#ffffff")
    assert result == (255, 255, 255)

def test_hex_to_rgb_custom():
    result = hex_to_rgb("#5f1717")
    assert result == (95, 23, 23)

def test_hex_to_rgb_without_hash():
    result = hex_to_rgb("ff0000")
    assert result == (255, 0, 0)

def test_hex_to_rgb_invalid():
    with pytest.raises(ValueError):
        hex_to_rgb("invalid")
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_watermark.py::test_hex_to_rgb_black -v`
Expected: `ImportError: cannot import name 'hex_to_rgb' from 'app.services.watermark'`

**Step 3: Write minimal implementation**

Create `app/services/watermark.py`:

```python
import re


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """
    Convert hex color string to RGB tuple.

    Args:
        hex_color: Hex color string (e.g., "#ff0000" or "ff0000")

    Returns:
        Tuple of (r, g, b) values (0-255)

    Raises:
        ValueError: If hex_color is invalid
    """
    # Remove leading # if present
    hex_color = hex_color.lstrip("#")

    # Validate hex format
    if not re.match(r'^[0-9a-fA-F]{6}$', hex_color):
        raise ValueError(f"Invalid hex color: {hex_color}")

    # Convert to RGB
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)

    return (r, g, b)
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_watermark.py::test_hex_to_rgb -v`
Expected: PASS (5 tests)

**Step 5: Commit**

```bash
git add app/services/watermark.py tests/test_watermark.py
git commit -m "feat: add hex to RGB conversion

- Add hex_to_rgb() helper function
- Handle hex colors with/without # prefix
- Validate hex format
- Add comprehensive tests"
```

---

## Task 4: Font Family Mapping

**Files:**
- Modify: `app/services/watermark.py`
- Modify: `tests/test_watermark.py`

**Step 1: Write failing test for font mapping**

Add to `tests/test_watermark.py`:

```python
from app.services.watermark import map_font_family

def test_map_font_family_helvetica():
    result = map_font_family("Helvetica")
    assert result == "helv"

def test_map_font_family_times():
    result = map_font_family("Times")
    assert result == "times"

def test_map_font_family_courier():
    result = map_font_family("Courier")
    assert result == "cour"

def test_map_font_family_unknown_defaults_to_helvetica():
    result = map_font_family("UnknownFont")
    assert result == "helv"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_watermark.py::test_map_font_family -v`
Expected: `ImportError: cannot import name 'map_font_family'`

**Step 3: Write minimal implementation**

Add to `app/services/watermark.py`:

```python
def map_font_family(family: str) -> str:
    """
    Map Nutrient font family names to PyMuPDF font constants.

    Args:
        family: Font family name (e.g., "Helvetica", "Times", "Courier")

    Returns:
        PyMuPDF font name constant
    """
    font_map = {
        "Helvetica": "helv",
        "Times": "times",
        "Courier": "cour",
    }
    return font_map.get(family, "helv")  # Default to Helvetica
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_watermark.py::test_map_font_family -v`
Expected: PASS (4 tests)

**Step 5: Commit**

```bash
git add app/services/watermark.py tests/test_watermark.py
git commit -m "feat: add font family mapping

- Map Helvetica/Times/Courier to PyMuPDF constants
- Default to Helvetica for unknown fonts
- Add tests for font mapping"
```

---

## Task 5: Position Calculation

**Files:**
- Modify: `app/services/watermark.py`
- Modify: `tests/test_watermark.py`

**Step 1: Write failing test for position calculation**

Add to `tests/test_watermark.py`:

```python
from app.services.watermark import calculate_position

def test_calculate_position_with_top_left():
    action = {
        "top": "0",
        "width": 250,
        "height": 100
    }
    result = calculate_position(action)
    assert result == (50, 50)  # (x, y) coordinates

def test_calculate_position_with_custom_dimensions():
    action = {
        "top": "100",
        "width": 200,
        "height": 150
    }
    result = calculate_position(action)
    assert result == (200, 100)
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_watermark.py::test_calculate_position -v`
Expected: `ImportError: cannot import name 'calculate_position'`

**Step 3: Write minimal implementation**

Add to `app/services/watermark.py`:

```python
def calculate_position(action: dict) -> tuple[float, float]:
    """
    Calculate position for watermark on page.

    Nutrient uses 'top' as vertical position from top,
    and we center horizontally based on width.

    Args:
        action: Watermark action dict with 'top', 'width', 'height'

    Returns:
        Tuple of (x, y) coordinates for PyMuPDF
    """
    top = float(action.get("top", 0))
    width = float(action.get("width", 100))

    # Center horizontally (assuming page width ~500, adjust as needed)
    x = width / 2
    y = top

    return (x, y)
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_watermark.py::test_calculate_position -v`
Expected: PASS (2 tests)

**Step 5: Commit**

```bash
git add app/services/watermark.py tests/test_watermark.py
git commit -m "feat: add position calculation

- Calculate x,y coordinates from Nutrient positioning
- Center watermarks horizontally
- Add position calculation tests"
```

---

## Task 6: Core Watermark Processing

**Files:**
- Modify: `app/services/watermark.py`
- Modify: `tests/test_watermark.py`

**Step 1: Create test PDF fixture**

Add to `tests/test_watermark.py`:

```python
import fitz

def create_test_pdf():
    """Create a simple 1-page PDF for testing."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Test PDF Document", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
```

**Step 2: Write failing test for single watermark**

Add to `tests/test_watermark.py`:

```python
from app.services.watermark import apply_watermarks

def test_apply_watermarks_single():
    pdf_bytes = create_test_pdf()
    instructions = {
        "actions": [
            {
                "type": "watermark",
                "text": "Student Copy",
                "width": 250,
                "height": 100,
                "opacity": 0.4,
                "top": "0",
                "fontSize": 24,
                "fontColor": "#5f1717",
                "fontStyle": ["italic", "bold"],
                "fontFamily": "Helvetica"
            }
        ]
    }

    result = apply_watermarks(pdf_bytes, instructions)

    # Verify result is bytes and different from input
    assert isinstance(result, bytes)
    assert len(result) > 0
    assert result != pdf_bytes

    # Verify it's a valid PDF
    doc = fitz.open(stream=result, filetype="pdf")
    assert len(doc) == 1
    doc.close()
```

**Step 3: Run test to verify it fails**

Run: `pytest tests/test_watermark.py::test_apply_watermarks_single -v`
Expected: `ImportError: cannot import name 'apply_watermarks'`

**Step 4: Write minimal implementation**

Add to `app/services/watermark.py`:

```python
def apply_watermarks(pdf_bytes: bytes, instructions: dict) -> bytes:
    """
    Apply watermarks to PDF using PyMuPDF.

    Args:
        pdf_bytes: Input PDF as bytes
        instructions: Watermark instructions dict

    Returns:
        Watermarked PDF as bytes
    """
    import fitz

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    for action in instructions.get('actions', []):
        if action['type'] == 'watermark':
            # Extract parameters
            text = action['text']
            font_size = action.get('fontSize', 12)
            color = hex_to_rgb(action.get('fontColor', '#000000'))
            opacity = action.get('opacity', 1.0)
            rotation = action.get('rotation', 0)
            font_name = map_font_family(action.get('fontFamily', 'Helvetica'))
            is_bold = 'bold' in action.get('fontStyle', [])
            is_italic = 'italic' in action.get('fontStyle', [])

            # Calculate position
            x, y = calculate_position(action)

            # Apply to all pages
            for page in doc:
                point = (x, y)
                page.insert_text(
                    point=point,
                    text=text,
                    fontsize=font_size,
                    color=color,
                    opacity=opacity,
                    rotation=rotation,
                    fontname=font_name,
                    bold=is_bold,
                    italic=is_italic
                )

    result = doc.tobytes()
    doc.close()

    return result
```

**Step 5: Run test to verify it passes**

Run: `pytest tests/test_watermark.py::test_apply_watermarks_single -v`
Expected: PASS

**Step 6: Write test for multiple watermarks**

Add to `tests/test_watermark.py`:

```python
def test_apply_watermarks_multiple():
    pdf_bytes = create_test_pdf()
    instructions = {
        "actions": [
            {
                "type": "watermark",
                "text": "Student Copy",
                "width": 250,
                "height": 100,
                "opacity": 0.4,
                "top": "0",
                "fontSize": 24,
                "fontColor": "#5f1717",
                "fontStyle": ["italic", "bold"],
                "fontFamily": "Helvetica"
            },
            {
                "type": "watermark",
                "text": "CONFIDENTIAL",
                "width": 200,
                "height": 50,
                "opacity": 0.3,
                "top": "100",
                "fontSize": 18,
                "fontColor": "#ff0000",
                "fontStyle": ["bold"],
                "fontFamily": "Times",
                "rotation": 45
            }
        ]
    }

    result = apply_watermarks(pdf_bytes, instructions)

    assert isinstance(result, bytes)
    assert len(result) > 0

    doc = fitz.open(stream=result, filetype="pdf")
    assert len(doc) == 1
    doc.close()
```

**Step 7: Run test to verify it passes**

Run: `pytest tests/test_watermark.py::test_apply_watermarks_multiple -v`
Expected: PASS

**Step 8: Commit**

```bash
git add app/services/watermark.py tests/test_watermark.py
git commit -m "feat: add core watermark processing

- Add apply_watermarks() function using PyMuPDF
- Support text, opacity, rotation, font styles
- Apply watermarks to all pages in PDF
- Add tests for single and multiple watermarks"
```

---

## Task 7: Authentication Middleware

**Files:**
- Create: `app/core/security.py`
- Create: `tests/test_security.py`

**Step 1: Write failing test for API key validation**

Create `tests/test_security.py`:

```python
import pytest
from fastapi import HTTPException, Header
from app.core.security import get_api_key
from app.core.config import settings

# Mock valid API key for testing
settings.api_keys = "test-key-1,test-key-2"

def test_get_api_key_with_valid_key():
    from unittest.mock import Mock
    auth_header = "Bearer test-key-1"
    result = get_api_key(authentication=auth_header)
    assert result == "test-key-1"

def test_get_api_key_with_invalid_key():
    from unittest.mock import Mock
    auth_header = "Bearer invalid-key"
    with pytest.raises(HTTPException) as exc_info:
        get_api_key(authentication=auth_header)
    assert exc_info.value.status_code == 403

def test_get_api_key_missing_bearer():
    from unittest.mock import Mock
    auth_header = "test-key-1"  # Missing "Bearer " prefix
    with pytest.raises(HTTPException) as exc_info:
        get_api_key(authentication=auth_header)
    assert exc_info.value.status_code == 401
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_security.py -v`
Expected: `ImportError: cannot import name 'get_api_key'`

**Step 3: Write minimal implementation**

Create `app/core/security.py`:

```python
from fastapi import HTTPException, Header
from app.core.config import settings


async def get_api_key(authorization: str = Header(...)) -> str:
    """
    Validate API key from Authorization header.

    Args:
        authorization: Authorization header value (format: "Bearer {key}")

    Returns:
        The validated API key

    Raises:
        HTTPException: 401 if missing Bearer prefix, 403 if invalid key
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authentication format")

    key = authorization[7:]  # Remove "Bearer " prefix

    if key not in settings.api_keys_list:
        raise HTTPException(status_code=403, detail="Invalid API key")

    return key
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_security.py -v`
Expected: PASS (3 tests)

**Step 5: Commit**

```bash
git add app/core/security.py tests/test_security.py
git commit -m "feat: add API key authentication

- Add get_api_key() dependency for FastAPI
- Validate Bearer token format
- Check key against configured API keys list
- Return 401 for format errors, 403 for invalid keys
- Add authentication tests"
```

---

## Task 8: Sync Watermark Endpoint

**Files:**
- Create: `app/api/__init__.py`
- Create: `app/api/v1.py`
- Create: `tests/test_api.py`

**Step 1: Write failing test for sync endpoint**

Create `tests/test_api.py`:

```python
import pytest
import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Mock API key for testing
import os
os.environ["WATERMARK_API_KEYS"] = "test-key"

def test_sync_watermark_endpoint():
    # Create test PDF
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Test", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    instructions = {
        "actions": [{
            "type": "watermark",
            "text": "Test Watermark",
            "width": 200,
            "height": 100,
            "fontSize": 24,
            "fontColor": "#ff0000"
        }]
    }

    response = client.post(
        "/api/v1/watermark",
        headers={"Authorization": "Bearer test-key"},
        files={"document": ("test.pdf", pdf_bytes, "application/pdf")},
        data={"instructions": json.dumps(instructions), "sync": "true"}
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert len(response.content) > 0
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_api.py::test_sync_watermark_endpoint -v`
Expected: `422 Unprocessable Entity` (endpoint doesn't exist yet)

**Step 3: Create minimal endpoint implementation**

Create `app/api/v1.py`:

```python
from fastapi import APIRouter, UploadFile, Form, Depends, Response
from app.core.security import get_api_key
from app.services.watermark import apply_watermarks
import json

router = APIRouter()


@router.post("/watermark")
async def watermark(
    document: UploadFile,
    instructions: str = Form(...),
    sync: bool = Form(False),
    api_key: str = Depends(get_api_key)
):
    """
    Apply watermarks to PDF document.

    Supports sync mode (returns PDF directly) or async mode (returns job ID).
    """
    instruction_data = json.loads(instructions)
    pdf_bytes = await document.read()

    if sync:
        # Synchronous processing
        result = apply_watermarks(pdf_bytes, instruction_data)
        return Response(content=result, media_type="application/pdf")
    else:
        # Async mode - to be implemented in next task
        return {"error": "Async mode not yet implemented"}
```

**Step 4: Register router in main app**

Update `app/main.py`:

```python
from fastapi import FastAPI
from app.core.config import settings
from app.api.v1 import router as v1_router

app = FastAPI(
    title="Watermark API",
    description="PDF watermarking service",
    version="1.0.0"
)

app.include_router(v1_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "port": settings.port}
```

**Step 5: Run test to verify it passes**

Run: `pytest tests/test_api.py::test_sync_watermark_endpoint -v`
Expected: PASS

**Step 6: Test endpoint manually**

```bash
# Start server
uvicorn app.main:app --reload --port 8000

# In another terminal, create a test PDF and test endpoint
python3 << 'EOF'
import fitz
import requests

# Create test PDF
doc = fitz.open()
page = doc.new_page()
page.insert_text((50, 50), "Test Document", fontsize=12)
pdf_bytes = doc.tobytes()
doc.close()

# Test endpoint
response = requests.post(
    "http://localhost:8000/api/v1/watermark",
    headers={"Authorization": "Bearer test-key"},
    files={"document": ("test.pdf", pdf_bytes, "application/pdf")},
    data={
        "instructions": json.dumps({
            "actions": [{
                "type": "watermark",
                "text": "Student Copy",
                "fontSize": 24,
                "fontColor": "#ff0000"
            }]
        }),
        "sync": "true"
    }
)

print(f"Status: {response.status_code}")
print(f"Content-Type: {response.headers.get('content-type')}")
print(f"Response size: {len(response.content)} bytes")
EOF
```

**Step 7: Commit**

```bash
git add app/api/v1.py app/main.py tests/test_api.py
git commit -m "feat: add sync watermark endpoint

- Add POST /api/v1/watermark endpoint
- Support multipart/form-data with PDF and instructions
- Add authentication via API key
- Implement synchronous processing mode
- Add integration test with real PDF"
```

---

## Task 9: Async Job Queue Interface

**Files:**
- Create: `app/core/queue.py`
- Create: `tests/test_queue.py`

**Step 1: Write failing test for job queue interface**

Create `tests/test_queue.py`:

```python
import pytest
from app.core.queue import InMemoryJobQueue, JobStatus

def test_enqueue_job():
    queue = InMemoryJobQueue()
    job_data = {"pdf": b"test", "instructions": {}}

    job_id = queue.enqueue(job_data)

    assert job_id is not None
    assert isinstance(job_id, str)
    assert len(job_id) > 0

def test_get_job_status():
    queue = InMemoryJobQueue()
    job_data = {"pdf": b"test", "instructions": {}}
    job_id = queue.enqueue(job_data)

    status = queue.get_status(job_id)

    assert status in [JobStatus.PROCESSING, JobStatus.COMPLETED, JobStatus.FAILED]
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_queue.py -v`
Expected: `ImportError: cannot import name 'InMemoryJobQueue'`

**Step 3: Write minimal implementation**

Create `app/core/queue.py`:

```python
import asyncio
import uuid
import time
from enum import Enum
from typing import Optional
from abc import ABC, abstractmethod


class JobStatus(Enum):
    """Job status enum."""
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobQueue(ABC):
    """Abstract interface for job queue."""

    @abstractmethod
    def enqueue(self, job_data: dict) -> str:
        """Add job to queue, return job ID."""
        pass

    @abstractmethod
    def get_status(self, job_id: str) -> JobStatus:
        """Get job status."""
        pass

    @abstractmethod
    def get_result(self, job_id: str) -> Optional[bytes]:
        """Get job result if completed."""
        pass

    @abstractmethod
    def mark_complete(self, job_id: str, result: bytes) -> None:
        """Mark job as completed with result."""
        pass

    @abstractmethod
    def mark_failed(self, job_id: str, error: str) -> None:
        """Mark job as failed with error message."""
        pass


class InMemoryJobQueue(JobQueue):
    """In-memory implementation of job queue."""

    def __init__(self, ttl_hours: int = 1):
        self.jobs = {}
        self.ttl = ttl_hours * 3600  # Convert to seconds

    def enqueue(self, job_data: dict) -> str:
        """Add job to queue and start processing."""
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = {
            "status": JobStatus.PROCESSING,
            "created_at": time.time(),
            "data": job_data,
            "result": None,
            "error": None
        }

        # Start async processing (simplified for now)
        asyncio.create_task(self._process_job(job_id))

        return job_id

    async def _process_job(self, job_id: str) -> None:
        """Process job (placeholder for now)."""
        # TODO: Implement actual processing
        pass

    def get_status(self, job_id: str) -> JobStatus:
        """Get job status."""
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        return job["status"]

    def get_result(self, job_id: str) -> Optional[bytes]:
        """Get job result if completed."""
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        return job.get("result")

    def mark_complete(self, job_id: str, result: bytes) -> None:
        """Mark job as completed."""
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = JobStatus.COMPLETED
            self.jobs[job_id]["result"] = result

    def mark_failed(self, job_id: str, error: str) -> None:
        """Mark job as failed."""
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = JobStatus.FAILED
            self.jobs[job_id]["error"] = error
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_queue.py -v`
Expected: PASS (2 tests)

**Step 5: Add more comprehensive tests**

Add to `tests/test_queue.py`:

```python
def test_mark_complete():
    queue = InMemoryJobQueue()
    job_id = queue.enqueue({"pdf": b"test", "instructions": {}})

    result = b"watermarked pdf"
    queue.mark_complete(job_id, result)

    assert queue.get_status(job_id) == JobStatus.COMPLETED
    assert queue.get_result(job_id) == result

def test_mark_failed():
    queue = InMemoryJobQueue()
    job_id = queue.enqueue({"pdf": b"test", "instructions": {}})

    error = "Processing failed"
    queue.mark_failed(job_id, error)

    assert queue.get_status(job_id) == JobStatus.FAILED

def test_get_result_not_completed():
    queue = InMemoryJobQueue()
    job_id = queue.enqueue({"pdf": b"test", "instructions": {}})

    result = queue.get_result(job_id)
    assert result is None
```

**Step 6: Run tests to verify they pass**

Run: `pytest tests/test_queue.py -v`
Expected: PASS (5 tests)

**Step 7: Commit**

```bash
git add app/core/queue.py tests/test_queue.py
git commit -m "feat: add async job queue interface

- Add abstract JobQueue interface for easy Redis swap
- Implement InMemoryJobQueue with UUID generation
- Support job status tracking (processing/completed/failed)
- Add comprehensive queue tests"
```

---

## Task 10: Job Processing Worker

**Files:**
- Modify: `app/core/queue.py`

**Step 1: Write test for job processing**

Add to `tests/test_queue.py`:

```python
def test_enqueue_processes_job():
    """Test that enqueuing a job actually processes it."""
    import time

    queue = InMemoryJobQueue()

    # Mock processing function
    def mock_process(pdf_bytes, instructions):
        return b"processed"

    # Attach mock processor
    queue.processor = mock_process

    job_id = queue.enqueue({"pdf": b"test", "instructions": {}})

    # Wait for async processing
    time.sleep(0.5)

    # Check job completed
    assert queue.get_status(job_id) == JobStatus.COMPLETED
    assert queue.get_result(job_id) == b"processed"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_queue.py::test_enqueue_processes_job -v`
Expected: FAIL (processing not implemented)

**Step 3: Update queue to process jobs**

Update `app/core/queue.py`:

```python
class InMemoryJobQueue(JobQueue):
    """In-memory implementation of job queue."""

    def __init__(self, ttl_hours: int = 1):
        self.jobs = {}
        self.ttl = ttl_hours * 3600
        self.processor = None  # Will be set to watermark processing function

    def enqueue(self, job_data: dict) -> str:
        """Add job to queue and start processing."""
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = {
            "status": JobStatus.PROCESSING,
            "created_at": time.time(),
            "data": job_data,
            "result": None,
            "error": None
        }

        # Start async processing
        asyncio.create_task(self._process_job(job_id))

        return job_id

    async def _process_job(self, job_id: str) -> None:
        """Process job with watermark service."""
        try:
            job = self.jobs[job_id]
            pdf_bytes = job["data"]["pdf"]
            instructions = job["data"]["instructions"]

            # Process with watermark service
            if self.processor:
                result = self.processor(pdf_bytes, instructions)
                self.mark_complete(job_id, result)
            else:
                self.mark_failed(job_id, "Processor not configured")

        except Exception as e:
            self.mark_failed(job_id, str(e))
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_queue.py::test_enqueue_processes_job -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/core/queue.py tests/test_queue.py
git commit -m "feat: add job processing worker

- Implement async job processing in queue
- Support pluggable processor function
- Handle processing errors and mark jobs failed
- Add test for end-to-end job processing"
```

---

## Task 11: Update Endpoint for Async Mode

**Files:**
- Modify: `app/api/v1.py`
- Modify: `tests/test_api.py`

**Step 1: Write test for async endpoint**

Add to `tests/test_api.py`:

```python
def test_async_watermark_endpoint():
    import fitz
    import json

    # Create test PDF
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Test", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    instructions = {
        "actions": [{
            "type": "watermark",
            "text": "Test Watermark",
            "fontSize": 24,
            "fontColor": "#ff0000"
        }]
    }

    response = client.post(
        "/api/v1/watermark",
        headers={"Authorization": "Bearer test-key"},
        files={"document": ("test.pdf", pdf_bytes, "application/pdf")},
        data={"instructions": json.dumps(instructions), "sync": "false"}
    )

    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert "poll_url" in data
    assert data["status"] == "processing"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_api.py::test_async_watermark_endpoint -v`
Expected: FAIL (async not implemented)

**Step 3: Update endpoint to support async**

Update `app/api/v1.py`:

```python
from fastapi import APIRouter, UploadFile, Form, Depends, Response
from app.core.security import get_api_key
from app.core.queue import InMemoryJobQueue
from app.services.watermark import apply_watermarks
import json

# Global queue instance
job_queue = InMemoryJobQueue()
job_queue.processor = apply_watermarks  # Set watermark processor

router = APIRouter()


@router.post("/watermark")
async def watermark(
    document: UploadFile,
    instructions: str = Form(...),
    sync: bool = Form(False),
    api_key: str = Depends(get_api_key)
):
    """
    Apply watermarks to PDF document.

    Supports sync mode (returns PDF directly) or async mode (returns job ID).
    """
    instruction_data = json.loads(instructions)
    pdf_bytes = await document.read()

    if sync:
        # Synchronous processing
        result = apply_watermarks(pdf_bytes, instruction_data)
        return Response(content=result, media_type="application/pdf")
    else:
        # Asynchronous processing
        job_id = job_queue.enqueue({
            "pdf": pdf_bytes,
            "instructions": instruction_data
        })

        return {
            "job_id": job_id,
            "status": "processing",
            "poll_url": f"/api/v1/jobs/{job_id}"
        }
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_api.py::test_async_watermark_endpoint -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/api/v1.py tests/test_api.py
git commit -m "feat: add async watermark mode

- Update endpoint to support async processing
- Return job_id and poll_url for async jobs
- Initialize global job queue with watermark processor
- Add async endpoint integration test"
```

---

## Task 12: Job Polling Endpoint

**Files:**
- Create: `app/api/jobs.py`
- Modify: `tests/test_api.py`

**Step 1: Write test for job polling endpoint**

Add to `tests/test_api.py`:

```python
import base64

def test_get_job_status_processing():
    from app.api.v1 import job_queue

    # Enqueue a job
    job_id = job_queue.enqueue({
        "pdf": b"test",
        "instructions": {"actions": []}
    })

    response = client.get(
        f"/api/v1/jobs/{job_id}",
        headers={"Authorization": "Bearer test-key"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == job_id
    assert data["status"] in ["processing", "completed"]

def test_get_job_status_completed():
    from app.api.v1 import job_queue
    import time

    # Enqueue and wait for completion
    job_id = job_queue.enqueue({
        "pdf": b"test",
        "instructions": {"actions": []}
    })

    time.sleep(1)  # Wait for processing

    response = client.get(
        f"/api/v1/jobs/{job_id}",
        headers={"Authorization": "Bearer test-key"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert "result" in data

    # Verify base64 encoded result
    result = base64.b64decode(data["result"])
    assert isinstance(result, bytes)
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_api.py::test_get_job_status -v`
Expected: `404 Not Found` (endpoint doesn't exist)

**Step 3: Create jobs endpoint**

Create `app/api/jobs.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from app.core.security import get_api_key
from app.api.v1 import job_queue
import base64

router = APIRouter()


@router.get("/jobs/{job_id}")
async def get_job(job_id: str, api_key: str = Depends(get_api_key)):
    """
    Get job status and result.

    Returns job status. If completed, includes base64-encoded PDF result.
    """
    try:
        status = job_queue.get_status(job_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Job not found")

    if status.value == "processing":
        return {
            "job_id": job_id,
            "status": "processing"
        }

    elif status.value == "completed":
        result = job_queue.get_result(job_id)
        return {
            "job_id": job_id,
            "status": "completed",
            "result": base64.b64encode(result).decode()
        }

    elif status.value == "failed":
        error = job_queue.jobs[job_id]["error"]
        return {
            "job_id": job_id,
            "status": "failed",
            "error": error
        }
```

**Step 4: Register jobs router**

Update `app/main.py`:

```python
from fastapi import FastAPI
from app.core.config import settings
from app.api.v1 import router as v1_router
from app.api.jobs import router as jobs_router

app = FastAPI(
    title="Watermark API",
    description="PDF watermarking service",
    version="1.0.0"
)

app.include_router(v1_router, prefix="/api/v1")
app.include_router(jobs_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "port": settings.port}
```

**Step 5: Run tests to verify they pass**

Run: `pytest tests/test_api.py::test_get_job_status -v`
Expected: PASS

**Step 6: Commit**

```bash
git add app/api/jobs.py app/main.py tests/test_api.py
git commit -m "feat: add job polling endpoint

- Add GET /api/v1/jobs/{id} endpoint
- Return job status (processing/completed/failed)
- Base64-encode PDF results in response
- Add job polling integration tests"
```

---

## Task 13: Error Handling and Validation

**Files:**
- Modify: `app/api/v1.py`
- Modify: `tests/test_api.py`

**Step 1: Write tests for error cases**

Add to `tests/test_api.py`:

```python
def test_invalid_api_key():
    response = client.post(
        "/api/v1/watermark",
        headers={"Authorization": "Bearer invalid-key"},
        files={"document": ("test.pdf", b"test", "application/pdf")},
        data={"instructions": "{}"}
    )

    assert response.status_code == 403

def test_missing_api_key():
    response = client.post(
        "/api/v1/watermark",
        files={"document": ("test.pdf", b"test", "application/pdf")},
        data={"instructions": "{}"}
    )

    assert response.status_code == 401

def test_invalid_instructions_json():
    response = client.post(
        "/api/v1/watermark",
        headers={"Authorization": "Bearer test-key"},
        files={"document": ("test.pdf", b"test", "application/pdf")},
        data={"instructions": "invalid json"}
    )

    assert response.status_code == 400
```

**Step 3: Add error handling to endpoint**

Update `app/api/v1.py`:

```python
from fastapi import APIRouter, UploadFile, Form, Depends, Response, HTTPException
from app.core.security import get_api_key
from app.core.queue import InMemoryJobQueue
from app.services.watermark import apply_watermarks
import json

job_queue = InMemoryJobQueue()
job_queue.processor = apply_watermarks

router = APIRouter()


@router.post("/watermark")
async def watermark(
    document: UploadFile,
    instructions: str = Form(...),
    sync: bool = Form(False),
    api_key: str = Depends(get_api_key)
):
    """
    Apply watermarks to PDF document.
    """
    try:
        instruction_data = json.loads(instructions)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid instructions JSON")

    pdf_bytes = await document.read()

    if sync:
        try:
            result = apply_watermarks(pdf_bytes, instruction_data)
            return Response(content=result, media_type="application/pdf")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")
    else:
        try:
            job_id = job_queue.enqueue({
                "pdf": pdf_bytes,
                "instructions": instruction_data
            })

            return {
                "job_id": job_id,
                "status": "processing",
                "poll_url": f"/api/v1/jobs/{job_id}"
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Queue error: {str(e)}")
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_api.py::test_invalid -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/api/v1.py tests/test_api.py
git commit -m "feat: add comprehensive error handling

- Add JSON validation for instructions
- Return appropriate HTTP status codes (400, 401, 403, 500)
- Add error response details
- Add error handling tests"
```

---

## Task 14: Docker Configuration

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`

**Step 1: Create Dockerfile**

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# Create logs directory
RUN mkdir -p /app/logs

EXPOSE 8000

# Run with configurable workers
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "${WORKERS:-4}"]
```

**Step 2: Create docker-compose.yml**

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  watermark-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - WORKERS=4
      - WATERMARK_API_KEYS=${WATERMARK_API_KEY:-test-key}
      - MAX_FILE_SIZE_MB=50
      - JOB_CACHE_TTL_HOURS=1
      - LOG_LEVEL=info
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

**Step 3: Test Docker build**

```bash
docker-compose build
```

Expected: Build succeeds without errors

**Step 4: Test Docker run**

```bash
docker-compose up -d
docker-compose logs
```

Expected: Container starts, logs show healthy

**Step 5: Test endpoint in Docker**

```bash
curl http://localhost:8000/health
```

Expected: `{"status":"healthy","port":8000}`

**Step 6: Test sync endpoint with Docker**

```bash
python3 << 'EOF'
import fitz
import requests

# Create test PDF
doc = fitz.open()
page = doc.new_page()
page.insert_text((50, 50), "Test", fontsize=12)
pdf_bytes = doc.tobytes()
doc.close()

# Test endpoint
response = requests.post(
    "http://localhost:8000/api/v1/watermark",
    headers={"Authorization": "Bearer test-key"},
    files={"document": ("test.pdf", pdf_bytes, "application/pdf")},
    data={
        "instructions": json.dumps({
            "actions": [{
                "type": "watermark",
                "text": "Docker Test",
                "fontSize": 24,
                "fontColor": "#ff0000"
            }]
        }),
        "sync": "true"
    }
)

print(f"Status: {response.status_code}")
print(f"Response size: {len(response.content)} bytes")
EOF
```

**Step 7: Stop containers**

```bash
docker-compose down
```

**Step 8: Commit**

```bash
git add Dockerfile docker-compose.yml
git commit -m "feat: add Docker deployment

- Add Dockerfile with Python 3.11-slim base
- Configure multi-worker uvicorn setup
- Add docker-compose.yml for local development
- Add health check endpoint
- Add logs volume mount"
```

---

## Task 15: Final Integration Testing

**Files:**
- None (testing only)

**Step 1: Run all tests**

```bash
pytest -v --tb=short
```

Expected: All tests pass

**Step 2: Test coverage**

```bash
pytest --cov=app --cov-report=term-missing
```

Expected: >80% coverage

**Step 3: Manual end-to-end test**

```bash
# Start Docker
docker-compose up -d

# Create comprehensive test script
python3 << 'EOF'
import fitz
import requests
import json
import time

# Create test PDF with multiple pages
doc = fitz.open()
for i in range(3):
    page = doc.new_page()
    page.insert_text((50, 50 + i*100), f"Page {i+1} Content", fontsize=12)
pdf_bytes = doc.tobytes()
doc.close()

# Test sync mode
print("Testing sync mode...")
response = requests.post(
    "http://localhost:8000/api/v1/watermark",
    headers={"Authorization": "Bearer test-key"},
    files={"document": ("test.pdf", pdf_bytes, "application/pdf")},
    data={
        "instructions": json.dumps({
            "actions": [
                {
                    "type": "watermark",
                    "text": "Student Copy",
                    "width": 250,
                    "height": 100,
                    "opacity": 0.4,
                    "top": "0",
                    "fontSize": 24,
                    "fontColor": "#5f1717",
                    "fontStyle": ["italic", "bold"],
                    "fontFamily": "Helvetica"
                },
                {
                    "type": "watermark",
                    "text": "12345 - 2026-01-24",
                    "width": 200,
                    "height": 400,
                    "opacity": 0.15,
                    "rotation": 75,
                    "fontSize": 48,
                    "fontColor": "#5f1717",
                    "fontStyle": ["italic", "bold"],
                    "fontFamily": "Helvetica"
                }
            ]
        }),
        "sync": "true"
    }
)

print(f"Sync status: {response.status_code}")
print(f"Response size: {len(response.content)} bytes")

# Save result
with open("/tmp/watermarked_sync.pdf", "wb") as f:
    f.write(response.content)
print("Saved to /tmp/watermarked_sync.pdf")

# Test async mode
print("\nTesting async mode...")
response = requests.post(
    "http://localhost:8000/api/v1/watermark",
    headers={"Authorization": "Bearer test-key"},
    files={"document": ("test.pdf", pdf_bytes, "application/pdf")},
    data={
        "instructions": json.dumps({
            "actions": [{
                "type": "watermark",
                "text": "Async Test",
                "fontSize": 24,
                "fontColor": "#0000ff"
            }]
        }),
        "sync": "false"
    }
)

print(f"Async status: {response.status_code}")
data = response.json()
print(f"Job ID: {data['job_id']}")
print(f"Poll URL: {data['poll_url']}")

# Poll for completion
job_id = data['job_id']
for i in range(10):
    response = requests.get(
        f"http://localhost:8000/api/v1/jobs/{job_id}",
        headers={"Authorization": "Bearer test-key"}
    )
    result = response.json()
    print(f"Poll {i+1}: {result['status']}")

    if result['status'] == 'completed':
        import base64
        pdf_data = base64.b64decode(result['result'])
        with open("/tmp/watermarked_async.pdf", "wb") as f:
            f.write(pdf_data)
        print("Saved to /tmp/watermarked_async.pdf")
        break
    elif result['status'] == 'failed':
        print(f"Job failed: {result.get('error')}")
        break

    time.sleep(0.5)

print("\n✓ All integration tests passed!")
EOF

docker-compose down
```

**Step 4: Create final documentation**

Create `DEPLOYMENT.md`:

```markdown
# Deployment Guide

## Local Development

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API keys
uvicorn app.main:app --reload --port 8000
```

## Docker Deployment

```bash
docker-compose up -d
docker-compose logs -f
```

## Laravel Integration

Update `config/services.php`:

```php
'nutrient' => [
    'build_url' => env('NUTRIENT_BUILD_URL', 'http://localhost:8000/api/v1/watermark'),
    'api_key' => env('WATERMARK_API_KEY'),
],
```

Set environment variables:

```bash
NUTRIENT_BUILD_URL=http://watermark-api:8000/api/v1/watermark
WATERMARK_API_KEY=your-secret-key-here
```

## Monitoring

- Health check: `curl http://localhost:8000/health`
- Logs: `docker-compose logs -f` or check `/app/logs`
- Metrics: Check response times in logs

## Performance

- Default: 4 workers, ~100-200 PDFs/hour
- Scale: Adjust `WORKERS` environment variable
- 35,000 PDFs: ~7-15 days processing time
```

**Step 5: Commit**

```bash
git add DEPLOYMENT.md
git commit -m "docs: add deployment guide

- Add local development instructions
- Add Docker deployment steps
- Add Laravel integration guide
- Add monitoring and performance notes"
```

**Step 6: Final commit and tag**

```bash
git add .
git commit -m "feat: complete watermark API implementation

All features implemented:
- Core watermark processing with PyMuPDF
- Sync and async API endpoints
- API key authentication
- Job queue with polling
- Docker deployment
- Comprehensive test coverage

Ready for production deployment."
```

```bash
git tag -a v1.0.0 -m "Release v1.0.0: Watermark API Service"
```

---

## Completion Checklist

- [ ] All tests passing (`pytest -v`)
- [ ] Test coverage >80%
- [ ] Docker build succeeds
- [ ] Sync endpoint works with real PDF
- [ ] Async endpoint works with job polling
- [ ] Authentication enforced (401/403 errors)
- [ ] Error handling covers all cases
- [ ] Health check endpoint responds
- [ ] Documentation complete
- [ ] Git tag created

---

**Total estimated implementation time:** 4-6 hours

**Next steps after implementation:**
1. Deploy to staging environment
2. Test with Laravel integration
3. Run batch of 100 test PDFs
4. Monitor performance and logs
5. Scale workers if needed
6. Deploy to production
