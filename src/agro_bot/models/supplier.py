"""Supplier model definitions."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None


class Supplier(BaseModel):
    name: str
    supplier_type: str
    region: str
    products: List[str]
    contact: ContactInfo = Field(default_factory=ContactInfo)
    notes: Optional[str] = None

    class Config:
        frozen = True
