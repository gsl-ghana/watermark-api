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
