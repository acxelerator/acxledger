"""Journal 集約の不変条件テスト。"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from acxledger import (
    Entry,
    EntrySide,
    Journal,
    Transaction,
    TransactionKind,
    TransactionSource,
)


def _tx() -> Transaction:
    return Transaction(
        date=date(2026, 6, 25),
        description="6月給与",
        kind=TransactionKind.INCOME,
        source=TransactionSource.MANUAL,
    )


def test_salary_compound_journal_is_valid() -> None:
    """給与のような借方4本+貸方1本の複合仕訳が通る。"""
    tx = _tx()
    bank, i_tax, r_tax, ins, salary = (uuid4() for _ in range(5))
    d, c = EntrySide.DEBIT, EntrySide.CREDIT
    journal = Journal(
        transaction=tx,
        entries=[
            Entry(
                transaction_id=tx.id, account_id=bank, side=d, amount=Decimal("240000")
            ),
            Entry(
                transaction_id=tx.id, account_id=i_tax, side=d, amount=Decimal("10000")
            ),
            Entry(
                transaction_id=tx.id, account_id=r_tax, side=d, amount=Decimal("20000")
            ),
            Entry(
                transaction_id=tx.id, account_id=ins, side=d, amount=Decimal("30000")
            ),
            Entry(
                transaction_id=tx.id,
                account_id=salary,
                side=c,
                amount=Decimal("300000"),
            ),
        ],
    )
    assert len(journal.entries) == 5


def test_unbalanced_journal_rejected() -> None:
    tx = _tx()
    with pytest.raises(ValidationError, match="not balanced"):
        Journal(
            transaction=tx,
            entries=[
                Entry(
                    transaction_id=tx.id,
                    account_id=uuid4(),
                    side=EntrySide.DEBIT,
                    amount=Decimal("100"),
                ),
                Entry(
                    transaction_id=tx.id,
                    account_id=uuid4(),
                    side=EntrySide.CREDIT,
                    amount=Decimal("1"),
                ),
            ],
        )


def test_single_entry_rejected() -> None:
    tx = _tx()
    with pytest.raises(ValidationError):
        Journal(
            transaction=tx,
            entries=[
                Entry(
                    transaction_id=tx.id,
                    account_id=uuid4(),
                    side=EntrySide.DEBIT,
                    amount=Decimal("100"),
                ),
            ],
        )


def test_mismatched_transaction_id_rejected() -> None:
    tx = _tx()
    other_tx_id = uuid4()
    with pytest.raises(ValidationError, match="must reference transaction"):
        Journal(
            transaction=tx,
            entries=[
                Entry(
                    transaction_id=tx.id,
                    account_id=uuid4(),
                    side=EntrySide.DEBIT,
                    amount=Decimal("100"),
                ),
                Entry(
                    transaction_id=other_tx_id,
                    account_id=uuid4(),
                    side=EntrySide.CREDIT,
                    amount=Decimal("100"),
                ),
            ],
        )
