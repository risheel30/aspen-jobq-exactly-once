from __future__ import annotations

from fastapi import FastAPI, HTTPException

from . import scheduler, store
from .models import JobCreate

app = FastAPI(title="jobq")


@app.on_event("startup")
def _startup() -> None:
    store.reset()


def _view(job: store.Job) -> dict:
    return {
        "id": job.id,
        "payload": job.payload,
        "kind": job.kind,
        "max_retries": job.max_retries,
        "interval": job.interval,
        "status": job.status,
        "lease_worker": job.lease_worker,
        "lease_expires_at": job.lease_expires_at,
        "retry_count": job.retry_count,
        "next_run": job.next_run,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/jobs", status_code=201)
def create_job(body: JobCreate):
    if body.id in store.jobs:
        raise HTTPException(status_code=409, detail="job already exists")
    job = store.Job(
        id=body.id,
        payload=body.payload,
        kind=body.kind,
        max_retries=body.max_retries,
        interval=body.interval,
    )
    store.jobs[job.id] = job
    return _view(job)


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = store.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return _view(job)


@app.post("/claim")
def claim(worker: str):
    job = scheduler.claim(worker)
    if job is None:
        return {"claimed": None}
    return {"claimed": _view(job)}


@app.post("/tick")
def tick(seconds: int):
    return {"now": store.advance(seconds)}


@app.post("/jobs/{job_id}/heartbeat")
def heartbeat(job_id: str, worker: str):
    if job_id not in store.jobs:
        raise HTTPException(status_code=404, detail="job not found")
    scheduler.heartbeat(job_id, worker)
    return _view(store.jobs[job_id])


@app.post("/jobs/{job_id}/complete")
def complete(job_id: str, worker: str):
    if job_id not in store.jobs:
        raise HTTPException(status_code=404, detail="job not found")
    try:
        scheduler.complete(job_id, worker)
    except scheduler.SchedulerError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return _view(store.jobs[job_id])


@app.post("/jobs/{job_id}/fail")
def fail(job_id: str, worker: str):
    if job_id not in store.jobs:
        raise HTTPException(status_code=404, detail="job not found")
    try:
        scheduler.fail(job_id, worker)
    except scheduler.SchedulerError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return _view(store.jobs[job_id])


@app.get("/jobs/{job_id}/executions")
def job_executions(job_id: str):
    runs = [e for e in store.executions if e["job_id"] == job_id]
    return {"job_id": job_id, "count": len(runs), "executions": runs}


@app.get("/jobs/{job_id}/events")
def job_events(job_id: str):
    evs = [e for e in store.events if e["job_id"] == job_id]
    return {"job_id": job_id, "count": len(evs), "events": evs}


@app.get("/deadletter")
def deadletter():
    return {"jobs": [j.id for j in store.jobs.values() if j.status == "deadletter"]}
