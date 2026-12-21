from decimal import Decimal

from app.db import PDF
from app.domain import (
    Document,
    Match,
    Payment,
    Stage,
    line_amount,
    summarize,
    transition,
    validate,
)
from app.repository import Snapshot
from app.schemas import InvoiceView, Item, OrderView, Payer, Step

STEPS = [
    Step(id=Stage.RECEIVED, label="Заявка получена"),
    Step(id=Stage.CURRENT, label="Подбор товаров"),
    Step(id=Stage.REVIEW, label="На согласовании"),
    Step(id=Stage.APPROVED, label="Согласовано"),
]
TEXT = {
    Stage.RECEIVED: (
        "Мы получили заявку и проверяем список товаров.",
        "От вас пока ничего не требуется.",
    ),
    Stage.CURRENT: (
        "Уточняем цену и срок отгрузки оставшегося товара.",
        "От вас пока ничего не требуется.",
    ),
    Stage.REVIEW: (
        "Подбор завершён. Последняя позиция исключена из предложения.",
        "Проверьте товары и сообщите менеджеру, согласны ли вы с предложением.",
    ),
    Stage.APPROVED: (
        "Вы согласовали предложение без последней позиции.",
        "Дождитесь подтверждения от менеджера.",
    ),
}


def kopecks(value: Decimal | None) -> int | None:
    return int(value * 100) if value is not None else None


def project(data: Snapshot, scenario: Stage) -> OrderView:
    order, customer, invoice = data.order, data.customer, data.invoice
    if order.currency != "RUB":
        raise ValueError("Неподдерживаемая валюта")
    items = []
    amounts = []
    for item, offer in data.items:
        if scenario == Stage.RECEIVED:
            offer = None
        status = Match.MATCHED if offer else Match.PENDING
        if not offer and scenario in (Stage.REVIEW, Stage.APPROVED):
            status = Match.EXCLUDED
        price = offer.price if offer else None
        amount = line_amount(item.quantity, price)
        amounts.append((status, amount))
        items.append(
            Item(
                id=item.position,
                clientName=item.client_name,
                supplierName=offer.supplier_name if offer else None,
                supplierSku=offer.sku if offer else None,
                quantity=item.quantity,
                unit=item.unit,
                unitPriceKopecks=kopecks(price),
                lineTotalKopecks=kopecks(amount),
                shippingEta=offer.eta if offer else None,
                status=status,
            )
        )
    summary = summarize(amounts)
    validate(scenario, summary)
    history = data.history.copy()
    if scenario == Stage.RECEIVED:
        history = history[:1]
    if scenario in (Stage.REVIEW, Stage.APPROVED):
        history.append(transition(history[-1], Stage.REVIEW, summary))
    if scenario == Stage.APPROVED:
        history.append(transition(history[-1], Stage.APPROVED, summary))
    if not history or history[-1] != scenario:
        raise ValueError("История не соответствует сценарию")
    available = bool(
        invoice
        and invoice.filename == PDF.name
        and summary.matched
        and PDF.is_file()
        and not PDF.is_symlink()
    )
    description, action = TEXT[scenario]
    return OrderView(
        number=order.number,
        scenario=scenario,
        scenarios=STEPS,
        status=scenario,
        steps=STEPS,
        description=description,
        action=action,
        history=history,
        paymentStatus=Payment(order.payment_status)
        if scenario != Stage.RECEIVED and invoice is not None
        else Payment.NOT_APPLICABLE,
        processedCount=summary.matched,
        pendingCount=summary.pending,
        excludedCount=summary.excluded,
        totalCount=len(items),
        currency="RUB",
        totalKopecks=kopecks(summary.total),
        payer=Payer(
            name=customer.name,
            inn=customer.inn,
            kpp=customer.kpp,
            address=customer.address,
            email=customer.email,
            isFictional=True,
            note=customer.note,
        ),
        invoice=InvoiceView(
            number=invoice.number if invoice and available else "",
            filename=PDF.name if available else "",
            isTraining=True,
            note=invoice.note if invoice else "Учебный счёт недоступен.",
            status=Document.AVAILABLE if available else Document.UNAVAILABLE,
            url=f"/api/v1/orders/{order.number}/invoice/download?scenario={scenario}"
            if available
            else None,
        ),
        items=items,
    )
