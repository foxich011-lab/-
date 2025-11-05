"""Supplier discovery helpers."""
from __future__ import annotations

from typing import List

from agro_bot.data_providers.base import DataProvider
from agro_bot.models.supplier import Supplier


class SupplierService:
    def __init__(self, provider: DataProvider) -> None:
        self._provider = provider

    def list_suppliers(self, product: str | None = None) -> List[Supplier]:
        return self._provider.list_suppliers(product)
