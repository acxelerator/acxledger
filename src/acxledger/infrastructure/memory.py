"""リポジトリの in-memory 実装（dict / list ベース）。

開発・テスト用。プロセス内のみで永続化はしない。application 層の Protocol を
構造的に満たすため、LedgerService にそのまま注入できる。
"""

from __future__ import annotations

from acxledger.domain import (
    Account,
    AccountId,
    Entry,
    Journal,
    Snapshot,
    TransactionId,
)


class InMemoryAccountRepository:
    """AccountRepository の in-memory 実装。"""

    def __init__(self) -> None:
        self._accounts: dict[AccountId, Account] = {}

    def add(self, account: Account) -> None:
        self._accounts[account.id] = account

    def get(self, account_id: AccountId) -> Account | None:
        return self._accounts.get(account_id)

    def list_all(self) -> list[Account]:
        return list(self._accounts.values())


class InMemoryJournalRepository:
    """JournalRepository の in-memory 実装。"""

    def __init__(self) -> None:
        self._journals: dict[TransactionId, Journal] = {}

    def add(self, journal: Journal) -> None:
        self._journals[journal.transaction.id] = journal

    def get(self, transaction_id: TransactionId) -> Journal | None:
        return self._journals.get(transaction_id)

    def list_all(self) -> list[Journal]:
        return list(self._journals.values())

    def entries_for_account(self, account_id: AccountId) -> list[Entry]:
        return [
            entry
            for journal in self._journals.values()
            for entry in journal.entries
            if entry.account_id == account_id
        ]


class InMemorySnapshotRepository:
    """SnapshotRepository の in-memory 実装。"""

    def __init__(self) -> None:
        self._snapshots: list[Snapshot] = []

    def add(self, snapshot: Snapshot) -> None:
        self._snapshots.append(snapshot)

    def list_for_account(self, account_id: AccountId) -> list[Snapshot]:
        return [s for s in self._snapshots if s.account_id == account_id]

    def latest_for_account(self, account_id: AccountId) -> Snapshot | None:
        items = self.list_for_account(account_id)
        return max(items, key=lambda s: s.measured_at) if items else None
