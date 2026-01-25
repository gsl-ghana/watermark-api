from fastapi import APIRouter, UploadFile, Form, Depends, Response, status
from app.core.security import get_api_key
from app.core.queue import InMemoryJobQueue
from app.services.watermark import apply_watermarks
import json

# Global queue instance
job_queue = InMemoryJobQueue()
job_queue.processor = apply_watermarks  # Set watermark processor

router = APIRouter()


@router.post("/watermark", status_code=status.HTTP_202_ACCEPTED)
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
        return Response(content=result, media_type="application/pdf", status_code=200)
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
