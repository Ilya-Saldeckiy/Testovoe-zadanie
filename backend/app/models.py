from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    inn: Mapped[str] = mapped_column(String(12))
    kpp: Mapped[str] = mapped_column(String(9))
    address: Mapped[str]
    email: Mapped[str]
    note: Mapped[str]
    is_fictional: Mapped[bool]


class Order(Base):
    __tablename__ = "orders"
    number: Mapped[str] = mapped_column(String(32), primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    currency: Mapped[str] = mapped_column(String(3))
    payment_status: Mapped[str]
    public_demo: Mapped[bool] = mapped_column(default=False)
    __table_args__ = (
        CheckConstraint("currency = 'RUB'"),
        CheckConstraint("payment_status in ('unpaid','not_applicable')"),
    )


class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"
    order_number: Mapped[str] = mapped_column(
        ForeignKey("orders.number"), primary_key=True
    )
    sequence: Mapped[int] = mapped_column(primary_key=True)
    stage: Mapped[str]
    __table_args__ = (
        CheckConstraint("sequence > 0"),
        CheckConstraint("stage in ('received','current','review','approved')"),
        UniqueConstraint("order_number", "stage"),
    )


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_number: Mapped[str] = mapped_column(ForeignKey("orders.number"))
    position: Mapped[int]
    client_name: Mapped[str]
    quantity: Mapped[int]
    unit: Mapped[str]
    __table_args__ = (
        UniqueConstraint("order_number", "position"),
        CheckConstraint("quantity > 0 AND position > 0"),
    )


class ProductOffer(Base):
    __tablename__ = "product_offers"
    item_id: Mapped[int] = mapped_column(ForeignKey("order_items.id"), primary_key=True)
    supplier_name: Mapped[str]
    sku: Mapped[str | None]
    price: Mapped[Decimal] = mapped_column(Numeric(16, 2))
    eta: Mapped[str | None]
    __table_args__ = (CheckConstraint("price >= 0"),)


class Invoice(Base):
    __tablename__ = "invoices"
    order_number: Mapped[str] = mapped_column(
        ForeignKey("orders.number"), primary_key=True
    )
    number: Mapped[str] = mapped_column(unique=True)
    filename: Mapped[str]
    note: Mapped[str]
    is_training: Mapped[bool]
