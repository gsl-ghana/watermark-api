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
