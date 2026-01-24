# Watermark API Implementation Plan

**Date:** 2026-01-23
**Status:** Ready for Implementation
**Author:** Claude (GSL) via Happy

## Overview

Incremental implementation of a self-hosted FastAPI service for PDF watermarking, designed as a Nutrient API drop-in replacement. Built layer-by-layer with validation at each step.

## Development Approach

**Strategy:** Incremental from scratch
- Build minimal working version of each layer
- Validate locally before adding complexity
- Use Python venv for fast iteration, Docker for integration tests
- Commit after each working component

**Build Order:** Core-first
1. Watermark processing (PyMuPDF)
2. Sync API endpoint
3. Authentication middleware
4. Async job queue
5. Job polling endpoint
6. Docker deployment

## Project Structure

```
watermark-api/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app factory
│   ├── api/
│   │   ├── __init__.py
│   │   ├── v1.py            # /api/v1/watermark endpoint
│   │   └── jobs.py          # /api/v1/jobs/{id} endpoint
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py        # Pydantic Settings
│   │   ├── security.py      # API key middleware
│   │   └── queue.py         # JobQueue interface (in-memory)
│   ├── services/
│   │   ├── __init__.py
│   │   └── watermark.py     # PyMuPDF processing
│   └── models/
│       ├── __init__.py
│       └── schemas.py       # Pydantic models
├── tests/
│   ├── __init__.py
│   ├── test_watermark.py    # Unit tests
│   └── test_api.py          # Integration tests
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Implementation Layers

### Layer 1: Core Watermark Processing (`services/watermark.py`)

**Components:**
- `hex_to_rgb(hex_color: str) -> tuple` - Convert hex to RGB (0-255)
- `map_font_family(family: str) -> str` - Map Helvetica/Times/Courier to PyMuPDF constants
- `calculate_position(action: dict) -> tuple` - Convert Nutrient positioning to page coordinates
- `apply_watermarks(pdf_bytes: bytes, instructions: dict) -> bytes` - Main processing function

**PyMuPDF operations:**
```python
doc = fitz.open(stream=pdf_bytes, filetype="pdf")
for page in doc:
    page.insert_text(
        point=calculate_position(action),
        text=action['text'],
        fontsize=action.get('fontSize', 12),
        color=rgb_tuple,
        opacity=action.get('opacity', 1.0),
        rotation=action.get('rotation', 0),
        fontname=font_constant,
        bold='bold' in action.get('fontStyle', []),
        italic='italic' in action.get('fontStyle', [])
    )
return doc.tobytes()
```

**Tests:**
- Single watermark on 1-page PDF
- Multiple watermarks on same document
- Edge cases: empty PDF, corrupt PDF, invalid instructions
- Color conversion, font mapping, position calculation

### Layer 2: Sync API & Auth (`api/v1.py`, `core/security.py`)

**FastAPI app (`main.py`):**
- Minimal app with CORS middleware
- `/health` endpoint for Docker health checks
- Structured JSON logging with request_id

**Authentication (`security.py`):**
```python
WATERMARK_API_KEYS = os.getenv("WATERMARK_API_KEYS", "").split(",")

async def get_api_key(authorization: str = Header(...)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401)
    key = authorization[7:]
    if key not in WATERMARK_API_KEYS:
        raise HTTPException(403)
    return key
```

**Sync endpoint (`api/v1.py`):**
```python
@app.post("/api/v1/watermark")
async def watermark(
    document: UploadFile,
    instructions: str,
    sync: bool = False,
    api_key: str = Depends(get_api_key)
):
    instruction_data = json.loads(instructions)
    pdf_bytes = await document.read()

    if sync:
        result = apply_watermarks(pdf_bytes, instruction_data)
        return Response(content=result, media_type="application/pdf")
    else:
        # Will be implemented in Layer 4
        raise HTTPException(501)
```

**Tests:**
- Auth: missing key (401), invalid key (403), valid key (success)
- Sync endpoint with real PDF
- File size limit (50MB)
- Invalid instruction JSON (400)

### Layer 3: Async Job Queue (`core/queue.py`)

**Abstract interface:**
```python
class JobQueue(ABC):
    @abstractmethod
    def enqueue(self, job_data: dict) -> str: ...

    @abstractmethod
    def get_status(self, job_id: str) -> JobStatus: ...

    @abstractmethod
    def get_result(self, job_id: str) -> Optional[bytes]: ...

    @abstractmethod
    def mark_complete(self, job_id: str, result: bytes): ...

    @abstractmethod
    def mark_failed(self, job_id: str, error: str): ...
```

**In-memory implementation:**
```python
class InMemoryJobQueue(JobQueue):
    def __init__(self, ttl_hours: int = 1):
        self.jobs = {}
        self.ttl = ttl_hours * 3600
        self._start_cleanup_task()

    def enqueue(self, job_data: dict) -> str:
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = {
            "status": "processing",
            "created_at": time.time(),
            "data": job_data
        }
        asyncio.create_task(self._process_job(job_id))
        return job_id
```

**Background worker:**
- Async task processes PDF with watermark service
- Stores result in memory dict
- Updates status to completed/failed
- TTL cleanup task removes old jobs

**Tests:**
- Job enqueueing returns valid UUID
- Status transitions: processing → completed
- Result retrieval returns correct bytes
- TTL cleanup doesn't affect active jobs
- Interface allows easy swap to RedisJobQueue

### Layer 4: Job Polling Endpoint (`api/jobs.py`)

**GET endpoint:**
```python
@app.get("/api/v1/jobs/{job_id}")
async def get_job(job_id: str, api_key: str = Depends(get_api_key)):
    status = queue.get_status(job_id)

    if status == JobStatus.PROCESSING:
        return {"job_id": job_id, "status": "processing"}

    elif status == JobStatus.COMPLETED:
        result = queue.get_result(job_id)
        return {
            "job_id": job_id,
            "status": "completed",
            "result": base64.b64encode(result).decode()
        }

    elif status == JobStatus.FAILED:
        error = queue.get_error(job_id)
        return {"job_id": job_id, "status": "failed", "error": error}
```

**Tests:**
- Poll during processing returns 200 with processing status
- Poll after completion returns base64-encoded PDF
- Poll after failure returns error message
- Invalid job_id returns 404

### Layer 5: Docker Deployment

**Dockerfile:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "${WORKERS:-4}"]
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  watermark-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - WORKERS=4
      - WATERMARK_API_KEYS=${WATERMARK_API_KEY}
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

**Environment variables:**
```bash
# Service
PORT=8000
WORKERS=4
LOG_LEVEL=info

# Authentication
WATERMARK_API_KEYS=key1,key2,key3

# Processing
MAX_FILE_SIZE_MB=50
JOB_CACHE_TTL_HOURS=1
```

**Integration test workflow:**
```bash
# Build and start
docker-compose up -d

# Test health
curl http://localhost:8000/health

# Test sync endpoint
curl -X POST http://localhost:8000/api/v1/watermark \
  -H "Authorization: Bearer test-key" \
  -F "document=@test.pdf" \
  -F "instructions={...}" \
  -F "sync=true" \
  -o output.pdf

# Test async endpoint
JOB_ID=$(curl -X POST http://localhost:8000/api/v1/watermark \
  -H "Authorization: Bearer test-key" \
  -F "document=@test.pdf" \
  -F "instructions={...}" \
  | jq -r '.job_id')

# Poll for result
curl http://localhost:8000/api/v1/jobs/$JOB_ID \
  -H "Authorization: Bearer test-key"

# Check logs
docker-compose logs -f
```

## Dependencies

**requirements.txt:**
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
httpx==0.25.2  # for testing
```

## Testing Strategy

**Standard coverage (Target: ~4-6 hours):**

Unit tests (`test_watermark.py`):
- Color conversion edge cases
- Font family mapping
- Position calculation
- Single and multiple watermark application
- Invalid PDF handling

Integration tests (`test_api.py`):
- Authentication: missing/invalid/valid keys
- Sync endpoint: happy path, errors, file size limits
- Async endpoint: job submission, polling, result retrieval
- Job status transitions
- Error responses with correct status codes

Test fixtures:
- Sample 1-page PDF for watermark testing
- Valid and invalid instruction JSON examples
- Mock API key for authenticated tests

## Development Workflow

1. **Setup:**
   ```bash
   python3.11 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   # Edit .env with your API keys
   ```

2. **Local development (venv):**
   ```bash
   uvicorn app.main:app --reload --port 8000
   # Fast iteration, no container rebuilds
   ```

3. **Run tests:**
   ```bash
   pytest -v
   pytest -v tests/test_watermark.py  # Specific module
   pytest -v --cov=app  # With coverage
   ```

4. **Docker integration tests:**
   ```bash
   docker-compose build
   docker-compose up -d
   # Run integration tests against container
   docker-compose down
   ```

5. **Commit frequently:**
   - After watermark processing works
   - After sync endpoint passes tests
   - After authentication works
   - After async queue processes jobs
   - After Docker deployment succeeds

## Migration from Nutrient API

**Laravel configuration change:**
```php
// config/services.php
'nutrient' => [
    'build_url' => env('NUTRIENT_BUILD_URL', 'http://localhost:8000/api/v1/watermark'),
    'api_key' => env('WATERMARK_API_KEY'),
],
```

**Environment variables:**
```bash
NUTRIENT_BUILD_URL=http://watermark-api:8000/api/v1/watermark
WATERMARK_API_KEY=your-secret-key-here
```

**Existing code requires no changes** - compatible with Nutrient API format.

## Performance Notes

**Expected throughput:**
- Single worker: ~25-50 PDFs/hour
- 4 workers (default): ~100-200 PDFs/hour
- 35,000 PDFs: ~7-15 days of processing

**Scaling options:**
- Vertical: Increase `WORKERS` environment variable
- Horizontal: Deploy multiple instances with load balancer (requires Redis queue)

**Monitoring:**
- Structured JSON logs to `/app/logs`
- Health check endpoint for container orchestration
- Request timing in logs for performance analysis

## Next Steps

1. Create project structure and virtual environment
2. Implement Layer 1 (watermark processing) with tests
3. Implement Layer 2 (sync API + auth) with tests
4. Implement Layer 3 (async queue) with tests
5. Implement Layer 4 (job polling) with tests
6. Implement Layer 5 (Docker deployment) with integration tests
7. Deploy and test with Laravel integration
8. Monitor first 100 jobs, scale workers if needed

**Ready to start implementation?**
