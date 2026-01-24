import pytest
from fastapi import HTTPException, Header
from app.core.security import get_api_key
from app.core.config import settings

# Mock valid API key for testing
settings.api_keys = "test-key-1,test-key-2"


@pytest.mark.asyncio
async def test_get_api_key_with_valid_key():
    auth_header = "Bearer test-key-1"
    result = await get_api_key(authorization=auth_header)
    assert result == "test-key-1"


@pytest.mark.asyncio
async def test_get_api_key_with_invalid_key():
    auth_header = "Bearer invalid-key"
    with pytest.raises(HTTPException) as exc_info:
        await get_api_key(authorization=auth_header)
    assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_get_api_key_missing_bearer():
    auth_header = "test-key-1"  # Missing "Bearer " prefix
    with pytest.raises(HTTPException) as exc_info:
        await get_api_key(authorization=auth_header)
    assert exc_info.value.status_code == 401
