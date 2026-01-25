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


def test_get_job_status_processing():
    import base64
    import fitz
    from app.api.v1 import job_queue

    # Set environment variable before creating app
    os.environ["WATERMARK_API_KEYS"] = "test-key"

    # Import app after setting env var
    from app.main import app
    from app.core.config import settings

    # Ensure settings picks up the env var
    settings.api_keys = "test-key"

    client = TestClient(app)

    # Create test PDF
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Test", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    # Enqueue a job
    job_id = job_queue.enqueue({
        "pdf": pdf_bytes,
        "instructions": {"actions": []}
    })

    response = client.get(
        f"/api/v1/jobs/{job_id}",
        headers={"Authorization": "Bearer test-key"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == job_id
    assert data["status"] in ["processing", "completed"]


def test_get_job_status_completed():
    import base64
    import time
    import fitz
    from app.api.v1 import job_queue

    # Set environment variable before creating app
    os.environ["WATERMARK_API_KEYS"] = "test-key"

    # Import app after setting env var
    from app.main import app
    from app.core.config import settings

    # Ensure settings picks up the env var
    settings.api_keys = "test-key"

    client = TestClient(app)

    # Create test PDF
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Test", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    # Enqueue and wait for completion
    job_id = job_queue.enqueue({
        "pdf": pdf_bytes,
        "instructions": {"actions": []}
    })

    time.sleep(1)  # Wait for processing

    response = client.get(
        f"/api/v1/jobs/{job_id}",
        headers={"Authorization": "Bearer test-key"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert "result" in data

    # Verify base64 encoded result
    result = base64.b64decode(data["result"])
    assert isinstance(result, bytes)


def test_get_job_status_not_found():
    # Set environment variable before creating app
    os.environ["WATERMARK_API_KEYS"] = "test-key"

    # Import app after setting env var
    from app.main import app
    from app.core.config import settings

    # Ensure settings picks up the env var
    settings.api_keys = "test-key"

    client = TestClient(app)

    # Test with non-existent job ID
    response = client.get(
        "/api/v1/jobs/nonexistent-job-id",
        headers={"Authorization": "Bearer test-key"}
    )

    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Job not found"


def test_invalid_api_key(client):
    response = client.post(
        "/api/v1/watermark",
        headers={"Authorization": "Bearer invalid-key"},
        files={"document": ("test.pdf", b"test", "application/pdf")},
        data={"instructions": "{}"}
    )

    assert response.status_code == 403


def test_missing_api_key(client):
    response = client.post(
        "/api/v1/watermark",
        files={"document": ("test.pdf", b"test", "application/pdf")},
        data={"instructions": "{}"}
    )

    assert response.status_code == 401


def test_invalid_instructions_json(client):
    response = client.post(
        "/api/v1/watermark",
        headers={"Authorization": "Bearer test-key"},
        files={"document": ("test.pdf", b"test", "application/pdf")},
        data={"instructions": "invalid json"}
    )

    assert response.status_code == 400
