"""Telegram bot implementation for agricultural analytics."""
from __future__ import annotations

import logging
from typing import List

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.ext import (
    Application,
    CallbackContext,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

from agro_bot.config import BotConfig, optional_webhook_url
from agro_bot.data_providers.local import LocalDataProvider
from agro_bot.services.pricing_service import PricingService, QuoteRequest
from agro_bot.services.supplier_service import SupplierService
from agro_bot.utils.text import format_quote, format_suppliers

logger = logging.getLogger(__name__)

SELECT_PRODUCT, SELECT_QUANTITY, SELECT_ORIGIN, SELECT_DESTINATION, SELECT_SERVICES, EXPECTED_PRICE, SUPPLIER_PRODUCT = range(7)


class AgroPricingBot:
    """High level wrapper that wires together application components."""

    def __init__(self, config: BotConfig) -> None:
        self.config = config
        self.provider = LocalDataProvider(config.data_path)
        self.pricing_service = PricingService(self.provider)
        self.supplier_service = SupplierService(self.provider)
        self.application = Application.builder().token(config.telegram_token).build()
        self._register_handlers()

    # Setup ------------------------------------------------------------
    def _register_handlers(self) -> None:
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("help", self.help))
        self.application.add_handler(CommandHandler("cancel", self.cancel))

        role_handler = CallbackQueryHandler(self.role_selected, pattern=r"^role:")
        self.application.add_handler(role_handler)

        price_conversation = ConversationHandler(
            entry_points=[CommandHandler("price", self.price_entry)],
            states={
                SELECT_PRODUCT: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_product)],
                SELECT_QUANTITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_quantity)],
                SELECT_ORIGIN: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_origin)],
                SELECT_DESTINATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_destination)],
                SELECT_SERVICES: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_services)],
                EXPECTED_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_expected_price)],
            },
            fallbacks=[CommandHandler("cancel", self.cancel_conversation)],
            name="price_conversation",
            persistent=False,
        )
        self.application.add_handler(price_conversation)

        supplier_conversation = ConversationHandler(
            entry_points=[CommandHandler("suppliers", self.suppliers_entry)],
            states={
                SUPPLIER_PRODUCT: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_supplier_product)
                ]
            },
            fallbacks=[CommandHandler("cancel", self.cancel_conversation)],
            name="suppliers_conversation",
            persistent=False,
        )
        self.application.add_handler(supplier_conversation)

    # Command handlers -------------------------------------------------
    async def start(self, update: Update, context: CallbackContext) -> None:
        keyboard = [
            [InlineKeyboardButton("Я производитель", callback_data="role:producer")],
            [InlineKeyboardButton("Я агент", callback_data="role:agent")],
            [InlineKeyboardButton("Я покупатель", callback_data="role:buyer")],
        ]
        if update.message:
            await update.message.reply_text(
                "Привет! Я бот для мониторинга агрорынка. Выберите, кем вы являетесь:",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )

    async def role_selected(self, update: Update, context: CallbackContext) -> None:
        query = update.callback_query
        if not query:
            return
        await query.answer()
        role = query.data.split(":", 1)[1]
        context.user_data["role"] = role
        messages = {
            "producer": "Отлично! Вы можете смотреть актуальные цены, логистику и работать с поставками.",
            "agent": "Отлично! Используйте /price для расчетов и /suppliers для поиска партнеров.",
            "buyer": "Рады помочь! Проверьте /price для оценки предложений и /suppliers для поиска поставщиков.",
        }
        await query.edit_message_text(messages.get(role, "Роль сохранена."))

    async def help(self, update: Update, context: CallbackContext) -> None:
        if update.message:
            await update.message.reply_text(
                "Команды:\n"
                " /price — расчет EXW и CPT с учетом услуг\n"
                " /suppliers — поиск поставщиков в демо-базе\n"
                " /cancel — выход из текущего диалога"
            )

    async def cancel(self, update: Update, context: CallbackContext) -> None:
        if update.message:
            await update.message.reply_text("Диалог завершен.", reply_markup=ReplyKeyboardRemove())

    async def cancel_conversation(self, update: Update, context: CallbackContext) -> int:
        if update.message:
            await update.message.reply_text("Диалог отменен.", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END

    # Price conversation -----------------------------------------------
    async def price_entry(self, update: Update, context: CallbackContext) -> int:
        products = ", ".join(self.provider.list_products())
        if update.message:
            await update.message.reply_text(
                "Введите название продукта. Доступные варианты: " + products
            )
        return SELECT_PRODUCT

    async def receive_product(self, update: Update, context: CallbackContext) -> int:
        product_name = update.message.text.strip()
        if not self.provider.get_product_pricing(product_name):
            await update.message.reply_text(
                "Не нашел такой продукт. Попробуйте еще раз или используйте /cancel."
            )
            return SELECT_PRODUCT
        context.user_data["product"] = product_name
        await update.message.reply_text("Введите объем в тоннах:")
        return SELECT_QUANTITY

    async def receive_quantity(self, update: Update, context: CallbackContext) -> int:
        try:
            quantity = float(update.message.text.replace(",", "."))
        except ValueError:
            await update.message.reply_text("Введите число, например 1200")
            return SELECT_QUANTITY
        if quantity <= 0:
            await update.message.reply_text("Объем должен быть положительным")
            return SELECT_QUANTITY
        context.user_data["quantity"] = quantity
        origins = sorted({route.origin for route in self.provider.all_routes()})
        await update.message.reply_text(
            "Введите точку отправки. Доступно: " + ", ".join(origins)
        )
        return SELECT_ORIGIN

    async def receive_origin(self, update: Update, context: CallbackContext) -> int:
        origin = update.message.text.strip()
        matches = self.provider.find_routes(origin)
        if not matches:
            await update.message.reply_text(
                "Нет маршрутов из этой точки. Попробуйте снова или введите /cancel."
            )
            return SELECT_ORIGIN
        context.user_data["origin"] = origin
        destinations = sorted({route.destination for route in matches})
        await update.message.reply_text(
            "Введите порт назначения. Доступно: " + ", ".join(destinations)
        )
        return SELECT_DESTINATION

    async def receive_destination(self, update: Update, context: CallbackContext) -> int:
        destination = update.message.text.strip()
        origin = context.user_data.get("origin")
        matches = self.provider.find_routes(origin, destination)
        if not matches:
            await update.message.reply_text(
                "Маршрут не найден. Укажите один из предложенных портов."
            )
            return SELECT_DESTINATION
        context.user_data["destination"] = destination

        product = self.provider.get_product_pricing(context.user_data["product"])
        processing = ", ".join(product.processing_services.keys()) or "—"
        packaging = ", ".join(product.packaging_options.keys()) or "—"
        await update.message.reply_text(
            "Укажите услуги (через запятую). Доступно:\n"
            f"Переработка: {processing}\n"
            f"Фасовка: {packaging}\n"
            "Если услуги не нужны, оставьте поле пустым или введите '-'."
        )
        return SELECT_SERVICES

    async def receive_services(self, update: Update, context: CallbackContext) -> int:
        raw = update.message.text.strip()
        if raw.lower() in {"-", "нет", ""}:
            services: List[str] = []
        else:
            services = [item.strip() for item in raw.split(",") if item.strip()]
        context.user_data["services"] = services
        await update.message.reply_text("Введите ожидаемую цену продажи CPT, RUB/т:")
        return EXPECTED_PRICE

    async def receive_expected_price(self, update: Update, context: CallbackContext) -> int:
        try:
            expected = float(update.message.text.replace(",", "."))
        except ValueError:
            await update.message.reply_text("Введите число, например 25500")
            return EXPECTED_PRICE
        context.user_data["expected_price"] = expected

        request = QuoteRequest(
            product=context.user_data["product"],
            quantity_tons=context.user_data["quantity"],
            origin=context.user_data["origin"],
            destination=context.user_data["destination"],
            selected_services=context.user_data.get("services", []),
            expected_sale_price_per_ton=expected,
        )
        try:
            quote = self.pricing_service.calculate_quote(request)
        except ValueError as exc:
            await update.message.reply_text(str(exc))
            return ConversationHandler.END

        await update.message.reply_text(format_quote(quote))
        for key in ("product", "quantity", "origin", "destination", "services", "expected_price"):
            context.user_data.pop(key, None)
        return ConversationHandler.END

    # Supplier conversation -------------------------------------------
    async def suppliers_entry(self, update: Update, context: CallbackContext) -> int:
        products = ", ".join(self.provider.list_products())
        if update.message:
            await update.message.reply_text(
                "Для какого продукта нужны поставщики? Доступно: " + products
            )
        return SUPPLIER_PRODUCT

    async def receive_supplier_product(self, update: Update, context: CallbackContext) -> int:
        product_name = update.message.text.strip()
        suppliers = self.supplier_service.list_suppliers(product_name)
        await update.message.reply_text(format_suppliers(suppliers))
        return ConversationHandler.END

    # Runner -----------------------------------------------------------
    def run(self) -> None:
        webhook_url = optional_webhook_url()
        if webhook_url:
            if not self.config.webhook_port:
                raise RuntimeError("WEBHOOK_PORT должен быть задан для режима webhook")
            logger.info("Starting bot in webhook mode")
            self.application.run_webhook(
                listen="0.0.0.0",
                port=self.config.webhook_port,
                url_path="",
                webhook_url=webhook_url,
            )
        else:
            logger.info("Starting bot in polling mode")
            self.application.run_polling()


def build_bot() -> AgroPricingBot:
    config = BotConfig.from_env()
    return AgroPricingBot(config)
