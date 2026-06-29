"""ドメインオブジェクト ↔ ORM モデルの相互変換。"""

from __future__ import annotations

from acxledger.domain import (
    Account,
    AccountType,
    Entry,
    EntrySide,
    Snapshot,
    Transaction,
    TransactionKind,
    TransactionSource,
)
from acxledger.infrastructure.db.models import (
    AccountORM,
    EntryORM,
    SnapshotORM,
    TransactionORM,
)


def account_to_orm(account: Account) -> AccountORM:
    return AccountORM(
        id=account.id,
        name=account.name,
        type=account.type.value,
        initial_balance=account.initial_balance,
    )


def account_to_domain(row: AccountORM) -> Account:
    return Account(
        id=row.id,
        name=row.name,
        type=AccountType(row.type),
        initial_balance=row.initial_balance,
    )


def transaction_to_orm(tx: Transaction) -> TransactionORM:
    return TransactionORM(
        id=tx.id,
        date=tx.date,
        description=tx.description,
        kind=tx.kind.value,
        source=tx.source.value,
    )


def transaction_to_domain(row: TransactionORM) -> Transaction:
    return Transaction(
        id=row.id,
        date=row.date,
        description=row.description,
        kind=TransactionKind(row.kind),
        source=TransactionSource(row.source),
    )


def entry_to_orm(entry: Entry) -> EntryORM:
    return EntryORM(
        id=entry.id,
        transaction_id=entry.transaction_id,
        account_id=entry.account_id,
        side=entry.side.value,
        amount=entry.amount,
    )


def entry_to_domain(row: EntryORM) -> Entry:
    return Entry(
        id=row.id,
        transaction_id=row.transaction_id,
        account_id=row.account_id,
        side=EntrySide(row.side),
        amount=row.amount,
    )


def snapshot_to_orm(snapshot: Snapshot) -> SnapshotORM:
    # id は ORM 側の代理キー（autoincrement）に任せる。
    return SnapshotORM(
        account_id=snapshot.account_id,
        measured_balance=snapshot.measured_balance,
        measured_at=snapshot.measured_at,
        note=snapshot.note,
    )


def snapshot_to_domain(row: SnapshotORM) -> Snapshot:
    return Snapshot(
        account_id=row.account_id,
        measured_balance=row.measured_balance,
        measured_at=row.measured_at,
        note=row.note,
    )
