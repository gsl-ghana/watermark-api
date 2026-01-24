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
