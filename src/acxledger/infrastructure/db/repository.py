"""リポジトリの SQLAlchemy 実装。

application 層のリポジトリ Protocol を構造的に満たす。3リポジトリは同一 Session を
共有して使う想定。書き込みメソッドは末尾で commit する（現状ユースケースは1操作=
1書き込みのため、これで原子性は保たれる。複数書き込みをまたぐ操作が出てきたら
Unit of Work の導入を検討する）。
"""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from acxledger.domain import (
    Account,
    AccountId,
    Entry,
    Journal,
    Snapshot,
    TransactionId,
)
from acxledger.infrastructure.db.mappers import (
    account_to_domain,
    account_to_orm,
    entry_to_domain,
    entry_to_orm,
    snapshot_to_domain,
    snapshot_to_orm,
    transaction_to_domain,
    transaction_to_orm,
)
from acxledger.infrastructure.db.models import (
    AccountORM,
    EntryORM,
    SnapshotORM,
    TransactionORM,
)


class SqlAlchemyAccountRepository:
    """AccountRepository の SQLAlchemy 実装。"""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, account: Account) -> None:
        self._session.merge(account_to_orm(account))
        self._session.commit()

    def get(self, account_id: AccountId) -> Account | None:
        row = self._session.get(AccountORM, account_id)
        return account_to_domain(row) if row is not None else None

    def list_all(self) -> list[Account]:
        rows = self._session.scalars(select(AccountORM)).all()
        return [account_to_domain(r) for r in rows]


class SqlAlchemyJournalRepository:
    """JournalRepository の SQLAlchemy 実装。"""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, journal: Journal) -> None:
        tx = journal.transaction
        self._session.merge(transaction_to_orm(tx))
        # 既存明細を入れ替える（同一 transaction の上書きに対応）。
        self._session.execute(delete(EntryORM).where(EntryORM.transaction_id == tx.id))
        for entry in journal.entries:
            self._session.add(entry_to_orm(entry))
        self._session.commit()

    def get(self, transaction_id: TransactionId) -> Journal | None:
        tx_row = self._session.get(TransactionORM, transaction_id)
        if tx_row is None:
            return None
        entry_rows = self._session.scalars(
            select(EntryORM).where(EntryORM.transaction_id == transaction_id)
        ).all()
        return Journal(
            transaction=transaction_to_domain(tx_row),
            entries=[entry_to_domain(r) for r in entry_rows],
        )

    def list_all(self) -> list[Journal]:
        tx_rows = self._session.scalars(select(TransactionORM)).all()
        journals: list[Journal] = []
        for tx_row in tx_rows:
            journal = self.get(tx_row.id)
            if journal is not None:
                journals.append(journal)
        return journals

    def entries_for_account(self, account_id: AccountId) -> list[Entry]:
        rows = self._session.scalars(
            select(EntryORM).where(EntryORM.account_id == account_id)
        ).all()
        return [entry_to_domain(r) for r in rows]


class SqlAlchemySnapshotRepository:
    """SnapshotRepository の SQLAlchemy 実装。"""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, snapshot: Snapshot) -> None:
        self._session.add(snapshot_to_orm(snapshot))
        self._session.commit()

    def list_for_account(self, account_id: AccountId) -> list[Snapshot]:
        rows = self._session.scalars(
            select(SnapshotORM).where(SnapshotORM.account_id == account_id)
        ).all()
        return [snapshot_to_domain(r) for r in rows]

    def latest_for_account(self, account_id: AccountId) -> Snapshot | None:
        row = self._session.scalars(
            select(SnapshotORM)
            .where(SnapshotORM.account_id == account_id)
            .order_by(SnapshotORM.measured_at.desc())
            .limit(1)
        ).first()
        return snapshot_to_domain(row) if row is not None else None
