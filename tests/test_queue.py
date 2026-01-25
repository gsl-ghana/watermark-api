import pytest
from app.core.queue import InMemoryJobQueue, JobStatus

def test_enqueue_job():
    queue = InMemoryJobQueue()
    job_data = {"pdf": b"test", "instructions": {}}

    job_id = queue.enqueue(job_data)

    assert job_id is not None
    assert isinstance(job_id, str)
    assert len(job_id) > 0

def test_get_job_status():
    queue = InMemoryJobQueue()
    job_data = {"pdf": b"test", "instructions": {}}
    job_id = queue.enqueue(job_data)

    status = queue.get_status(job_id)

    assert status in [JobStatus.PROCESSING, JobStatus.COMPLETED, JobStatus.FAILED]

def test_mark_complete():
    queue = InMemoryJobQueue()
    job_id = queue.enqueue({"pdf": b"test", "instructions": {}})

    result = b"watermarked pdf"
    queue.mark_complete(job_id, result)

    assert queue.get_status(job_id) == JobStatus.COMPLETED
    assert queue.get_result(job_id) == result

def test_mark_failed():
    queue = InMemoryJobQueue()
    job_id = queue.enqueue({"pdf": b"test", "instructions": {}})

    error = "Processing failed"
    queue.mark_failed(job_id, error)

    assert queue.get_status(job_id) == JobStatus.FAILED

def test_get_result_not_completed():
    queue = InMemoryJobQueue()
    job_id = queue.enqueue({"pdf": b"test", "instructions": {}})

    result = queue.get_result(job_id)
    assert result is None
