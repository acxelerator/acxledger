"""LedgerService（ユースケース）のテスト。in-memory リポジトリを注入する。"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import pytest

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
from acxledger.application import (
    AccountNotFoundError,
    DuplicateAccountError,
    LedgerService,
    SnapshotNotFoundError,
    UnknownAccountError,
)
from acxledger.infrastructure import (
    InMemoryAccountRepository,
    InMemoryJournalRepository,
    InMemorySnapshotRepository,
)


def _service() -> LedgerService:
    return LedgerService(
        InMemoryAccountRepository(),
        InMemoryJournalRepository(),
        InMemorySnapshotRepository(),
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


def test_open_account_then_duplicate_rejected() -> None:
    svc = _service()
    bank = Account(name="銀行", type=AccountType.ASSET)
    svc.open_account(bank)
    assert svc.get_account_balance(bank.id) == Decimal("0")
    with pytest.raises(DuplicateAccountError):
        svc.open_account(bank)


def test_record_journal_updates_balances() -> None:
    svc = _service()
    bank = Account(
        name="銀行", type=AccountType.ASSET, initial_balance=Decimal("10000")
    )
    salary = Account(name="給与収入", type=AccountType.REVENUE)
    svc.open_account(bank)
    svc.open_account(salary)

    svc.record_journal(_salary_journal(bank, salary))

    # 資産は借方で増える: 10000 + 300000
    assert svc.get_account_balance(bank.id) == Decimal("310000")
    # 収益は貸方で増える（normal 方向で正）: 0 + 300000
    assert svc.get_account_balance(salary.id) == Decimal("300000")


def test_record_journal_with_unknown_account_rejected() -> None:
    svc = _service()
    bank = Account(name="銀行", type=AccountType.ASSET)
    salary = Account(name="給与収入", type=AccountType.REVENUE)
    svc.open_account(bank)  # salary は未登録
    with pytest.raises(UnknownAccountError):
        svc.record_journal(_salary_journal(bank, salary))


def test_balance_for_unknown_account_rejected() -> None:
    svc = _service()
    missing = Account(name="未登録", type=AccountType.ASSET)
    with pytest.raises(AccountNotFoundError):
        svc.get_account_balance(missing.id)


def test_reconcile_uses_latest_snapshot() -> None:
    svc = _service()
    bank = Account(
        name="銀行", type=AccountType.ASSET, initial_balance=Decimal("10000")
    )
    salary = Account(name="給与収入", type=AccountType.REVENUE)
    svc.open_account(bank)
    svc.open_account(salary)
    svc.record_journal(_salary_journal(bank, salary))  # 帳簿 310000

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
    assert r.measured_balance == Decimal("309000")  # 最新が採用される
    assert r.difference == Decimal("-1000")
    assert r.is_matched is False


def test_reconcile_without_snapshot_rejected() -> None:
    svc = _service()
    bank = Account(name="銀行", type=AccountType.ASSET)
    svc.open_account(bank)
    with pytest.raises(SnapshotNotFoundError):
        svc.reconcile_account(bank.id)
