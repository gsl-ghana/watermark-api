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
