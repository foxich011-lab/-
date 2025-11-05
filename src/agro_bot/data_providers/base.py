"""Abstract data provider interfaces."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable, List, Optional

from agro_bot.models.logistics import LogisticRoute
from agro_bot.models.pricing import ProductPricing
from agro_bot.models.supplier import Supplier


class DataProvider(ABC):
    """Defines how market information is retrieved."""

    @abstractmethod
    def list_products(self) -> Iterable[str]:
        """Return the product names that the provider knows about."""

    @abstractmethod
    def get_product_pricing(self, product: str) -> Optional[ProductPricing]:
        """Return pricing info for a product, if known."""

    @abstractmethod
    def find_routes(self, origin: str, destination: Optional[str] = None) -> List[LogisticRoute]:
        """Return matching logistic routes."""

    @abstractmethod
    def all_routes(self) -> List[LogisticRoute]:
        """Return all known routes."""

    @abstractmethod
    def list_suppliers(self, product: Optional[str] = None) -> List[Supplier]:
        """Return suppliers optionally filtered by product."""
