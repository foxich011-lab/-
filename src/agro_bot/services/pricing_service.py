"""Pricing and profitability calculations."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

from agro_bot.data_providers.base import DataProvider
from agro_bot.models.logistics import LogisticRoute
from agro_bot.models.pricing import ProductPricing


@dataclass
class QuoteRequest:
    product: str
    quantity_tons: float
    origin: str
    destination: str
    selected_services: List[str]
    expected_sale_price_per_ton: float


@dataclass
class QuoteResult:
    product: ProductPricing
    route: LogisticRoute
    exw_price_per_ton: float
    exw_total: float
    cpt_price_per_ton: float
    cpt_total: float
    total_processing_cost: float
    total_packaging_cost: float
    total_logistic_cost: float
    margin_per_ton: float
    margin_total: float
    profitable: bool
    messages: List[str]


class PricingService:
    """Coordinates pricing, logistics and profitability calculations."""

    def __init__(self, provider: DataProvider, logistic_markup: float = 0.0) -> None:
        self._provider = provider
        self._logistic_markup = logistic_markup

    def calculate_quote(self, request: QuoteRequest) -> QuoteResult:
        product = self._provider.get_product_pricing(request.product)
        if not product:
            raise ValueError(f"Не удалось найти цену для продукта: {request.product}")

        route_candidates = self._provider.find_routes(request.origin, request.destination)
        if not route_candidates:
            raise ValueError(
                "Нет подходящего маршрута логистики. Убедитесь, что указаны корректные точки."
            )
        route = route_candidates[0]

        processing_costs, packaging_costs = self._split_services(product, request.selected_services)

        exw_price_per_ton = product.base_price_per_ton + processing_costs + packaging_costs
        exw_total = exw_price_per_ton * request.quantity_tons

        logistic_rate = route.rate_per_ton * (1 + self._logistic_markup)
        logistic_total = logistic_rate * request.quantity_tons

        cpt_price_per_ton = exw_price_per_ton + logistic_rate
        cpt_total = cpt_price_per_ton * request.quantity_tons

        margin_per_ton = request.expected_sale_price_per_ton - cpt_price_per_ton
        margin_total = margin_per_ton * request.quantity_tons
        profitable = margin_per_ton > 0

        messages: List[str] = []
        if profitable:
            messages.append("Сделка выглядит рентабельной по указанной цене реализации.")
        else:
            messages.append("Сделка нерентабельна при текущих параметрах. Рассмотрите изменение условий.")

        messages.append(
            "Учитывайте, что данные основаны на открытых источниках и требуют дополнительной проверки."
        )

        return QuoteResult(
            product=product,
            route=route,
            exw_price_per_ton=exw_price_per_ton,
            exw_total=exw_total,
            cpt_price_per_ton=cpt_price_per_ton,
            cpt_total=cpt_total,
            total_processing_cost=processing_costs * request.quantity_tons,
            total_packaging_cost=packaging_costs * request.quantity_tons,
            total_logistic_cost=logistic_total,
            margin_per_ton=margin_per_ton,
            margin_total=margin_total,
            profitable=profitable,
            messages=messages,
        )

    def _split_services(
        self, product: ProductPricing, selected_services: List[str]
    ) -> tuple[float, float]:
        processing = 0.0
        packaging = 0.0
        selected = {service.strip().lower() for service in selected_services if service.strip()}
        for name, value in product.processing_services.items():
            if name.lower() in selected:
                processing += value
        for name, value in product.packaging_options.items():
            if name.lower() in selected:
                packaging += value
        return processing, packaging
