from fastapi import APIRouter, UploadFile, Form, Depends, Response, status, HTTPException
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
    try:
        instruction_data = json.loads(instructions)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid instructions JSON")

    pdf_bytes = await document.read()

    if sync:
        # Synchronous processing
        try:
            result = apply_watermarks(pdf_bytes, instruction_data)
            return Response(content=result, media_type="application/pdf", status_code=200)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")
    else:
        # Asynchronous processing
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
