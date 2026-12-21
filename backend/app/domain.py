from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class Stage(StrEnum):
    RECEIVED = "received"
    CURRENT = "current"
    REVIEW = "review"
    APPROVED = "approved"


class Match(StrEnum):
    PENDING = "pending"
    MATCHED = "matched"
    EXCLUDED = "excluded"


class Payment(StrEnum):
    UNPAID = "unpaid"
    NOT_APPLICABLE = "not_applicable"


class Document(StrEnum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


NEXT = {
    Stage.RECEIVED: Stage.CURRENT,
    Stage.CURRENT: Stage.REVIEW,
    Stage.REVIEW: Stage.APPROVED,
}


@dataclass(frozen=True)
class Summary:
    matched: int
    pending: int
    excluded: int
    total: Decimal | None


def line_amount(quantity: int, price: Decimal | None) -> Decimal | None:
    if quantity <= 0 or (
        price is not None and (price < 0 or price != price.quantize(Decimal("0.01")))
    ):
        raise ValueError("Недопустимая цена или количество")
    return None if price is None else price * quantity


def summarize(lines: list[tuple[Match, Decimal | None]]) -> Summary:
    amounts: list[Decimal] = []
    pending = 0
    for status, amount in lines:
        if status == Match.PENDING:
            pending += 1
        if status == Match.MATCHED and amount is None:
            raise ValueError("Подобранному товару нужна цена")
        if amount is not None:
            if status != Match.MATCHED or amount < 0:
                raise ValueError("Стоимость указана неверно")
            amounts.append(amount)
    return Summary(
        len(amounts),
        pending,
        len(lines) - len(amounts) - pending,
        sum(amounts, Decimal(0)) if amounts else None,
    )


def validate(stage: Stage, summary: Summary) -> None:
    if stage == Stage.RECEIVED and (summary.matched or summary.excluded):
        raise ValueError("Подбор ещё не начат")
    if stage in (Stage.REVIEW, Stage.APPROVED) and (
        summary.pending or not summary.matched
    ):
        raise ValueError("Нельзя согласовать незавершённое или пустое предложение")


def transition(previous: Stage, target: Stage, summary: Summary) -> Stage:
    if NEXT.get(previous) != target:
        raise ValueError("Недопустимый переход")
    validate(target, summary)
    return target
