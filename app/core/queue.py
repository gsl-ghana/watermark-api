import asyncio
import uuid
import time
from enum import Enum
from typing import Optional
from abc import ABC, abstractmethod


class JobStatus(Enum):
    """Job status enum."""
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobQueue(ABC):
    """Abstract interface for job queue."""

    @abstractmethod
    def enqueue(self, job_data: dict) -> str:
        """Add job to queue, return job ID."""
        pass

    @abstractmethod
    def get_status(self, job_id: str) -> JobStatus:
        """Get job status."""
        pass

    @abstractmethod
    def get_result(self, job_id: str) -> Optional[bytes]:
        """Get job result if completed."""
        pass

    @abstractmethod
    def mark_complete(self, job_id: str, result: bytes) -> None:
        """Mark job as completed with result."""
        pass

    @abstractmethod
    def mark_failed(self, job_id: str, error: str) -> None:
        """Mark job as failed with error message."""
        pass


class InMemoryJobQueue(JobQueue):
    """In-memory implementation of job queue."""

    def __init__(self, ttl_hours: int = 1):
        self.jobs = {}
        self.ttl = ttl_hours * 3600  # Convert to seconds
        self.processor = None  # Will be set to watermark processing function

    def enqueue(self, job_data: dict) -> str:
        """Add job to queue and start processing."""
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = {
            "status": JobStatus.PROCESSING,
            "created_at": time.time(),
            "data": job_data,
            "result": None,
            "error": None
        }

        # Start async processing in background
        try:
            loop = asyncio.get_running_loop()
            # If we're in an async context, create_task works
            asyncio.create_task(self._process_job(job_id))
        except RuntimeError:
            # No running event loop, create one and run the task
            asyncio.run(self._process_job(job_id))

        return job_id

    async def _process_job(self, job_id: str) -> None:
        """Process job with watermark service."""
        try:
            job = self.jobs[job_id]
            pdf_bytes = job["data"]["pdf"]
            instructions = job["data"]["instructions"]

            # Process with watermark service
            if self.processor:
                result = self.processor(pdf_bytes, instructions)
                self.mark_complete(job_id, result)
            else:
                self.mark_failed(job_id, "Processor not configured")

        except Exception as e:
            self.mark_failed(job_id, str(e))

    def get_status(self, job_id: str) -> JobStatus:
        """Get job status."""
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        return job["status"]

    def get_result(self, job_id: str) -> Optional[bytes]:
        """Get job result if completed."""
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        return job.get("result")

    def mark_complete(self, job_id: str, result: bytes) -> None:
        """Mark job as completed."""
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = JobStatus.COMPLETED
            self.jobs[job_id]["result"] = result

    def mark_failed(self, job_id: str, error: str) -> None:
        """Mark job as failed."""
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = JobStatus.FAILED
            self.jobs[job_id]["error"] = error
