from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Job:
    id: str
    payload: str = ""
    kind: str = "once"
    max_retries: int = 0
    interval: Optional[int] = None
    status: str = "pending"
    lease_worker: Optional[str] = None
    lease_expires_at: Optional[int] = None
    retry_count: int = 0
    next_run: int = 0


@dataclass
class Attempt:
    id: int
    job_id: str
    worker: str
    expires_at: int
    retry_count: int = 0


clock: Dict[str, int] = {"now": 0}
jobs: Dict[str, Job] = {}
attempts: List[Attempt] = []
executions: List[dict] = []
events: List[dict] = []

_attempt_seq = 0

LEASE_TTL = 30


def now() -> int:
    return clock["now"]


def advance(seconds: int) -> int:
    clock["now"] = clock["now"] + seconds
    return clock["now"]


def next_attempt_id() -> int:
    global _attempt_seq
    _attempt_seq += 1
    return _attempt_seq


def latest_attempt(job_id: str, worker: str) -> Optional[Attempt]:
    for attempt in reversed(attempts):
        if attempt.job_id == job_id and attempt.worker == worker:
            return attempt
    return None


def reset() -> None:
    global _attempt_seq
    clock["now"] = 0
    jobs.clear()
    attempts.clear()
    executions.clear()
    events.clear()
    _attempt_seq = 0
