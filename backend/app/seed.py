import asyncio
import csv
from decimal import Decimal

from sqlalchemy import text

from app.db import MATERIALS, PDF, PUBLIC_NUMBER, engine, sessions
from app.domain import Match, Payment, Stage, line_amount, summarize, transition
from app.models import (
    Customer,
    Invoice,
    Order,
    OrderItem,
    OrderStatusHistory,
    ProductOffer,
)
from app.schemas import Source


def load() -> Source:
    source = Source.model_validate_json((MATERIALS / "order.json").read_bytes())
    with (MATERIALS / "positions.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    amounts: list[tuple[Match, Decimal | None]] = []
    for row, item in zip(rows, source.items, strict=True):
        if row != {
            k: "" if v is None else str(v) for k, v in item.model_dump().items()
        }:
            raise ValueError(f"Расхождение CSV и JSON в позиции {item.id}")
        price = (
            Decimal(item.unitPriceKopecks) / 100
            if item.unitPriceKopecks is not None
            else None
        )
        amount = line_amount(item.quantity, price)
        if (amount * 100 if amount is not None else None) != item.lineTotalKopecks:
            raise ValueError("Неверная сумма позиции")
        if (
            bool(item.supplierName) != (item.status == Match.MATCHED)
            or item.status == Match.EXCLUDED
        ):
            raise ValueError("Неверный статус подбора")
        amounts.append((item.status, amount))
    summary = summarize(amounts)
    if (
        source.number != PUBLIC_NUMBER
        or source.invoice.filename != PDF.name
        or source.paymentStatus != Payment.UNPAID
        or summary.total is None
        or summary.total * 100 != source.totalKopecks
        or len(rows) != source.totalCount
        or summary.matched != source.processedCount
    ):
        raise ValueError("Проверьте реквизиты и итог заявки")
    transition(Stage.RECEIVED, Stage.CURRENT, summary)
    return source


async def seed() -> None:
    data = load()
    async with sessions.begin() as session:
        await session.execute(text("SELECT pg_advisory_xact_lock(853933)"))
        if await session.get(Order, data.number):
            return
        payer = data.payer
        customer = Customer(
            name=payer.name,
            inn=payer.inn,
            kpp=payer.kpp,
            address=payer.address,
            email=payer.email,
            is_fictional=payer.isFictional,
            note=payer.note,
        )
        session.add(customer)
        await session.flush()
        session.add(
            Order(
                number=data.number,
                customer_id=customer.id,
                currency=data.currency,
                payment_status=data.paymentStatus,
                public_demo=True,
            )
        )
        await session.flush()
        invoice = data.invoice
        session.add(
            Invoice(
                order_number=data.number,
                number=invoice.number,
                filename=invoice.filename,
                note=invoice.note,
                is_training=invoice.isTraining,
            )
        )
        for index, stage in enumerate([Stage.RECEIVED, Stage.CURRENT], 1):
            session.add(
                OrderStatusHistory(
                    order_number=data.number, sequence=index, stage=stage
                )
            )
        for item in data.items:
            record = OrderItem(
                order_number=data.number,
                position=item.id,
                client_name=item.clientName,
                quantity=item.quantity,
                unit=item.unit,
            )
            session.add(record)
            await session.flush()
            if item.unitPriceKopecks is not None:
                session.add(
                    ProductOffer(
                        item_id=record.id,
                        supplier_name=item.supplierName,
                        sku=item.supplierSku,
                        price=Decimal(item.unitPriceKopecks) / 100,
                        eta=item.shippingEta,
                    )
                )


async def main() -> None:
    try:
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
