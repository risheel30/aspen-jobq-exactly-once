from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    id: str = Field(..., min_length=1)
    payload: str = ""
    kind: str = "once"
    max_retries: int = 0
    interval: Optional[int] = None
