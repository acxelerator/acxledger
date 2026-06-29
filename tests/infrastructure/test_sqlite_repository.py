"""SQLAlchemy リポジトリのテスト。

in-memory SQLite に対し、ラウンドトリップと LedgerService への注入を検証する
（in-memory 実装と同じシナリオが通る＝ Protocol を満たす drop-in 実装である）。
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from acxledger import (
    Account,
    AccountType,
    Entry,
    EntrySide,
    Journal,
    Snapshot,
    Transaction,
    TransactionKind,
    TransactionSource,
)
from acxledger.application import LedgerService, UnknownAccountError
from acxledger.infrastructure.db import (
    SqlAlchemyAccountRepository,
    SqlAlchemyJournalRepository,
    SqlAlchemySnapshotRepository,
    create_all,
)


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    create_all(engine)
    with Session(engine) as s:
        yield s


def _service(session: Session) -> LedgerService:
    return LedgerService(
        SqlAlchemyAccountRepository(session),
        SqlAlchemyJournalRepository(session),
        SqlAlchemySnapshotRepository(session),
    )


def _salary_journal(bank: Account, salary: Account) -> Journal:
    tx = Transaction(
        date=date(2026, 6, 25),
        description="6月給与",
        kind=TransactionKind.INCOME,
        source=TransactionSource.MANUAL,
    )
    return Journal(
        transaction=tx,
        entries=[
            Entry(
                transaction_id=tx.id,
                account_id=bank.id,
                side=EntrySide.DEBIT,
                amount=Decimal("300000"),
            ),
            Entry(
                transaction_id=tx.id,
                account_id=salary.id,
                side=EntrySide.CREDIT,
                amount=Decimal("300000"),
            ),
        ],
    )


def test_account_roundtrip(session: Session) -> None:
    repo = SqlAlchemyAccountRepository(session)
    bank = Account(
        name="銀行", type=AccountType.ASSET, initial_balance=Decimal("12345.67")
    )
    repo.add(bank)
    loaded = repo.get(bank.id)
    assert loaded == bank  # Decimal 精度も保持される


def test_journal_roundtrip(session: Session) -> None:
    accounts = SqlAlchemyAccountRepository(session)
    journals = SqlAlchemyJournalRepository(session)
    bank = Account(name="銀行", type=AccountType.ASSET)
    salary = Account(name="給与収入", type=AccountType.REVENUE)
    accounts.add(bank)
    accounts.add(salary)
    journal = _salary_journal(bank, salary)
    journals.add(journal)

    loaded = journals.get(journal.transaction.id)
    assert loaded is not None
    assert loaded.transaction == journal.transaction
    assert sorted(loaded.entries, key=lambda e: e.amount) == sorted(
        journal.entries, key=lambda e: e.amount
    )


def test_service_record_and_balance(session: Session) -> None:
    svc = _service(session)
    bank = Account(
        name="銀行", type=AccountType.ASSET, initial_balance=Decimal("10000")
    )
    salary = Account(name="給与収入", type=AccountType.REVENUE)
    svc.open_account(bank)
    svc.open_account(salary)
    svc.record_journal(_salary_journal(bank, salary))

    assert svc.get_account_balance(bank.id) == Decimal("310000")
    assert svc.get_account_balance(salary.id) == Decimal("300000")


def test_service_unknown_account_rejected(session: Session) -> None:
    svc = _service(session)
    bank = Account(name="銀行", type=AccountType.ASSET)
    salary = Account(name="給与収入", type=AccountType.REVENUE)
    svc.open_account(bank)  # salary は未登録
    with pytest.raises(UnknownAccountError):
        svc.record_journal(_salary_journal(bank, salary))


def test_service_reconcile_latest_snapshot(session: Session) -> None:
    svc = _service(session)
    bank = Account(
        name="銀行", type=AccountType.ASSET, initial_balance=Decimal("10000")
    )
    salary = Account(name="給与収入", type=AccountType.REVENUE)
    svc.open_account(bank)
    svc.open_account(salary)
    svc.record_journal(_salary_journal(bank, salary))

    svc.record_snapshot(
        Snapshot(
            account_id=bank.id,
            measured_balance=Decimal("100"),
            measured_at=datetime(2026, 6, 1, 9, 0),
        )
    )
    svc.record_snapshot(
        Snapshot(
            account_id=bank.id,
            measured_balance=Decimal("309000"),
            measured_at=datetime(2026, 6, 25, 18, 0),
        )
    )

    r = svc.reconcile_account(bank.id)
    assert r.book_balance == Decimal("310000")
    assert r.measured_balance == Decimal("309000")
    assert r.difference == Decimal("-1000")
    assert r.is_matched is False
