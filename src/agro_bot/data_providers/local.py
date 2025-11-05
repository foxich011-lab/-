"""Local JSON-backed provider for demo purposes."""
from __future__ import annotations

import json
import os
from functools import cached_property
from typing import Dict, List, Optional

from agro_bot.data_providers.base import DataProvider
from agro_bot.models.logistics import LogisticRoute
from agro_bot.models.pricing import ProductPricing
from agro_bot.models.supplier import Supplier


class LocalDataProvider(DataProvider):
    """Loads demo data bundled with the project."""

    def __init__(self, data_dir: str) -> None:
        self._data_dir = data_dir

    # Internal helpers -------------------------------------------------
    def _load_json(self, filename: str) -> List[Dict]:
        path = os.path.join(self._data_dir, filename)
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @cached_property
    def _product_index(self) -> Dict[str, ProductPricing]:
        products = {
            item["name"].lower(): ProductPricing(
                name=item["name"],
                base_price_per_ton=item["base_price"],
                currency=item.get("currency", "RUB"),
                unit=item.get("unit", "тонна"),
                processing_services=item.get("processing_costs", {}),
                packaging_options=item.get("packaging_options", {}),
            )
            for item in self._load_json("sample_products.json")
        }
        return products

    @cached_property
    def _routes(self) -> List[LogisticRoute]:
        return [
            LogisticRoute(**route)
            for route in self._load_json("sample_logistics.json")
        ]

    @cached_property
    def _suppliers(self) -> List[Supplier]:
        return [Supplier(**entry) for entry in self._load_json("sample_suppliers.json")]

    # DataProvider interface -------------------------------------------
    def list_products(self) -> List[str]:
        return [pricing.name for pricing in self._product_index.values()]

    def get_product_pricing(self, product: str) -> Optional[ProductPricing]:
        return self._product_index.get(product.lower())

    def find_routes(self, origin: str, destination: Optional[str] = None) -> List[LogisticRoute]:
        origin_lower = origin.lower()
        destination_lower = destination.lower() if destination else None
        matches: List[LogisticRoute] = []
        for route in self._routes:
            if route.origin.lower() != origin_lower:
                continue
            if destination_lower and route.destination.lower() != destination_lower:
                continue
            matches.append(route)
        return matches

    def all_routes(self) -> List[LogisticRoute]:
        return list(self._routes)

    def list_suppliers(self, product: Optional[str] = None) -> List[Supplier]:
        if not product:
            return list(self._suppliers)

        product_lower = product.lower()
        return [
            supplier
            for supplier in self._suppliers
            if any(prod.lower() == product_lower for prod in supplier.products)
        ]
