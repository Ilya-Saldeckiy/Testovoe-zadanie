from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import PUBLIC_NUMBER
from app.domain import Stage
from app.models import (
    Customer,
    Invoice,
    Order,
    OrderItem,
    OrderStatusHistory,
    ProductOffer,
)


@dataclass
class Snapshot:
    order: Order
    customer: Customer
    invoice: Invoice | None
    history: list[Stage]
    items: list[tuple[OrderItem, ProductOffer | None]]


async def find_public(session: AsyncSession, number: str) -> Snapshot | None:
    if number != PUBLIC_NUMBER:
        return None
    result = await session.execute(
        select(Order, Customer, Invoice)
        .join(Customer)
        .outerjoin(Invoice)
        .where(Order.number == number, Order.public_demo, Customer.is_fictional)
    )
    row = result.one_or_none()
    if not row:
        return None
    order, customer, invoice = row
    history = await session.scalars(
        select(OrderStatusHistory.stage)
        .where(OrderStatusHistory.order_number == number)
        .order_by(OrderStatusHistory.sequence)
    )
    items = await session.execute(
        select(OrderItem, ProductOffer)
        .outerjoin(ProductOffer)
        .where(OrderItem.order_number == number)
        .order_by(OrderItem.position)
    )
    return Snapshot(
        order,
        customer,
        invoice if invoice and invoice.is_training else None,
        [Stage(value) for value in history],
        [(item, offer) for item, offer in items],
    )
