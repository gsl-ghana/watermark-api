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
