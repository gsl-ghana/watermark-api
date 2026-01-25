import pytest
import json
import os
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    # Set environment variable before creating app
    os.environ["WATERMARK_API_KEYS"] = "test-key"

    # Import app after setting env var
    from app.main import app
    from app.core.config import settings

    # Ensure settings picks up the env var
    settings.api_keys = "test-key"

    return TestClient(app)


def test_sync_watermark_endpoint(client):
    # Create test PDF
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Test", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    instructions = {
        "actions": [{
            "type": "watermark",
            "text": "Test Watermark",
            "width": 200,
            "height": 100,
            "fontSize": 24,
            "fontColor": "#ff0000"
        }]
    }

    response = client.post(
        "/api/v1/watermark",
        headers={"Authorization": "Bearer test-key"},
        files={"document": ("test.pdf", pdf_bytes, "application/pdf")},
        data={"instructions": json.dumps(instructions), "sync": "true"}
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert len(response.content) > 0


def test_async_watermark_endpoint(client):
    import fitz

    # Create test PDF
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Test", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    instructions = {
        "actions": [{
            "type": "watermark",
            "text": "Test Watermark",
            "fontSize": 24,
            "fontColor": "#ff0000"
        }]
    }

    response = client.post(
        "/api/v1/watermark",
        headers={"Authorization": "Bearer test-key"},
        files={"document": ("test.pdf", pdf_bytes, "application/pdf")},
        data={"instructions": json.dumps(instructions), "sync": "false"}
    )

    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert "poll_url" in data
    assert data["status"] == "processing"
