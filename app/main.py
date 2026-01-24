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
