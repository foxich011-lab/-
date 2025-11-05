"""Utility formatting helpers."""
from __future__ import annotations

from agro_bot.services.pricing_service import QuoteResult
from agro_bot.models.supplier import Supplier


def _money(value: float) -> str:
    return format(value, ",.0f").replace(",", " ")


def format_quote(result: QuoteResult) -> str:
    lines = [
        f"\u2705 Расчет для: {result.product.name}",
        f"EXW: {_money(result.exw_price_per_ton)} {result.product.currency}/т (всего {_money(result.exw_total)} {result.product.currency})",
        f"CPT {result.route.destination}: {_money(result.cpt_price_per_ton)} {result.product.currency}/т (всего {_money(result.cpt_total)} {result.product.currency})",
        "",
        "Детализация затрат:",
        f"  • Переработка: {_money(result.total_processing_cost)} {result.product.currency}",
        f"  • Упаковка: {_money(result.total_packaging_cost)} {result.product.currency}",
        f"  • Логистика ({result.route.mode}): {_money(result.total_logistic_cost)} {result.route.currency}",
        "",
        f"Маржа: {_money(result.margin_per_ton)} {result.product.currency}/т (всего {_money(result.margin_total)} {result.product.currency})",
    ]
    lines.extend(result.messages)
    lines.append(
        f"Маршрут: {result.route.origin} → {result.route.destination} ({result.route.transit_days} дн.)"
    )
    return "\n".join(lines)


def format_suppliers(suppliers: list[Supplier]) -> str:
    if not suppliers:
        return "Поставщики не найдены в демо-базе. Попробуйте изменить запрос."

    blocks = []
    for supplier in suppliers:
        lines = [
            f"\U0001F4E6 {supplier.name}",
            f"Тип: {supplier.supplier_type}",
            f"Регион: {supplier.region}",
            "Продукция: " + ", ".join(supplier.products),
        ]
        if supplier.contact.phone:
            lines.append(f"Телефон: {supplier.contact.phone}")
        if supplier.contact.email:
            lines.append(f"Email: {supplier.contact.email}")
        if supplier.contact.website:
            lines.append(f"Сайт: {supplier.contact.website}")
        if supplier.notes:
            lines.append(f"Заметки: {supplier.notes}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)
