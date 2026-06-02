from __future__ import annotations

from typing import Optional

from . import store


class SchedulerError(Exception):
    pass


def _claimable(job: store.Job) -> bool:
    if job.status == "pending" and job.next_run <= store.now():
        return True
    if job.status == "leased" and job.lease_expires_at is not None and job.lease_expires_at <= store.now():
        return True
    return False


def claim(worker: str) -> Optional[store.Job]:
    for job in store.jobs.values():
        if _claimable(job):
            job.status = "leased"
            job.lease_worker = worker
            job.lease_expires_at = store.now() + store.LEASE_TTL
            store.attempts.append(
                store.Attempt(store.next_attempt_id(), job.id, worker, job.lease_expires_at)
            )
            return job
    return None


def heartbeat(job_id: str, worker: str) -> None:
    job = store.jobs[job_id]
    if job.lease_worker == worker:
        job.lease_expires_at = store.now() + store.LEASE_TTL


def complete(job_id: str, worker: str) -> None:
    job = store.jobs[job_id]
    store.executions.append({"job_id": job_id, "worker": worker, "at": store.now()})
    store.events.append({"job_id": job_id, "worker": worker, "type": "completed", "at": store.now()})
    if job.kind == "cron":
        job.status = "pending"
        job.lease_worker = None
        job.lease_expires_at = None
        job.next_run = store.now() + (job.interval or 0)
    else:
        job.status = "done"
        job.lease_worker = None
        job.lease_expires_at = None


def fail(job_id: str, worker: str) -> None:
    job = store.jobs[job_id]
    attempt = store.latest_attempt(job_id, worker)
    if attempt is None:
        return
    attempt.retry_count += 1
    if attempt.retry_count > job.max_retries:
        job.status = "deadletter"
        job.lease_worker = None
        job.lease_expires_at = None
    else:
        job.status = "pending"
        job.lease_worker = None
        job.lease_expires_at = None
        job.next_run = store.now()
