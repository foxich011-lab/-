"""Logistic data models."""
from __future__ import annotations

from pydantic import BaseModel


class LogisticRoute(BaseModel):
    origin: str
    destination: str
    mode: str
    rate_per_ton: float
    currency: str = "RUB"
    transit_days: int

    class Config:
        frozen = True
