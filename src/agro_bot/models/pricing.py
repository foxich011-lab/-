"""Product pricing models."""
from __future__ import annotations

from typing import Dict

from pydantic import BaseModel, Field


class ServiceCost(BaseModel):
    name: str
    cost_per_ton: float


class ProductPricing(BaseModel):
    name: str
    base_price_per_ton: float
    currency: str = "RUB"
    unit: str = "тонна"
    processing_services: Dict[str, float] = Field(default_factory=dict)
    packaging_options: Dict[str, float] = Field(default_factory=dict)

    class Config:
        frozen = True
