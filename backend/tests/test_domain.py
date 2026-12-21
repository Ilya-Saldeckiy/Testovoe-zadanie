from decimal import Decimal

import pytest

from app.domain import Match, Stage, line_amount, summarize, transition, validate


def test_money() -> None:
    assert line_amount(3, Decimal("0.29")) == Decimal("0.87")
    assert line_amount(2, None) is None
    assert summarize([(Match.PENDING, None)]).total is None
    result = summarize([(Match.MATCHED, Decimal(0)), (Match.PENDING, None)])
    assert result.total == Decimal(0)
    assert result.matched == result.pending == 1
    assert summarize(
        [(Match.MATCHED, Decimal("12.34")), (Match.PENDING, None)]
    ).total == Decimal("12.34")


@pytest.mark.parametrize(("quantity", "price"), [(0, "1"), (1, "-1"), (2, "0.003")])
def test_bad_amount(quantity: int, price: str) -> None:
    with pytest.raises(ValueError):
        line_amount(quantity, Decimal(price))


def test_invalid_match() -> None:
    with pytest.raises(ValueError):
        summarize([(Match.MATCHED, None)])
    with pytest.raises(ValueError):
        summarize([(Match.PENDING, Decimal(0))])


def test_transitions() -> None:
    complete = summarize([(Match.MATCHED, Decimal(10)), (Match.EXCLUDED, None)])
    pending = summarize([(Match.MATCHED, Decimal(10)), (Match.PENDING, None)])
    assert transition(Stage.RECEIVED, Stage.CURRENT, pending) == Stage.CURRENT
    assert transition(Stage.CURRENT, Stage.REVIEW, complete) == Stage.REVIEW
    assert transition(Stage.REVIEW, Stage.APPROVED, complete) == Stage.APPROVED
    with pytest.raises(ValueError):
        transition(Stage.CURRENT, Stage.REVIEW, pending)
    with pytest.raises(ValueError):
        transition(Stage.CURRENT, Stage.APPROVED, complete)
    with pytest.raises(ValueError):
        transition(Stage.APPROVED, Stage.REVIEW, complete)
    with pytest.raises(ValueError):
        validate(Stage.RECEIVED, complete)
