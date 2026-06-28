"""ユースケース（アプリケーションサービス）。

ドメインオブジェクト・ドメインサービスとリポジトリを協調させ、業務操作を提供する。
リポジトリは Protocol で受け取り、具体実装には依存しない。
"""

from __future__ import annotations

from acxledger.application.errors import (
    AccountNotFoundError,
    DuplicateAccountError,
    SnapshotNotFoundError,
    UnknownAccountError,
)
from acxledger.application.repository import (
    AccountRepository,
    JournalRepository,
    SnapshotRepository,
)
from acxledger.domain import (
    Account,
    AccountId,
    Amount,
    Journal,
    Reconciliation,
    Snapshot,
    account_balance,
    reconcile,
)


class LedgerService:
    """台帳の業務操作をまとめたアプリケーションサービス。"""

    def __init__(
        self,
        accounts: AccountRepository,
        journals: JournalRepository,
        snapshots: SnapshotRepository,
    ) -> None:
        self._accounts = accounts
        self._journals = journals
        self._snapshots = snapshots

    def open_account(self, account: Account) -> None:
        """口座を新規登録する。既存 ID は拒否する。"""
        if self._accounts.get(account.id) is not None:
            raise DuplicateAccountError(f"account already exists: {account.id}")
        self._accounts.add(account)

    def record_journal(self, journal: Journal) -> None:
        """仕訳を記帳する。

        Journal は生成時点で貸借一致が保証されている。ここでは追加で「全 Entry が
        登録済みの口座を参照しているか」を検証してから保存する。
        """
        unknown = [
            e.account_id
            for e in journal.entries
            if self._accounts.get(e.account_id) is None
        ]
        if unknown:
            raise UnknownAccountError(f"entries reference unknown accounts: {unknown}")
        self._journals.add(journal)

    def record_snapshot(self, snapshot: Snapshot) -> None:
        """実測残高スナップショットを記録する。"""
        self._require_account(snapshot.account_id)
        self._snapshots.add(snapshot)

    def get_account_balance(self, account_id: AccountId) -> Amount:
        """口座の帳簿残高を normal balance 方向で算出する。"""
        account = self._require_account(account_id)
        entries = self._journals.entries_for_account(account_id)
        return account_balance(account, entries)

    def reconcile_account(self, account_id: AccountId) -> Reconciliation:
        """口座の帳簿残高と最新スナップショットを照合する。"""
        account = self._require_account(account_id)
        snapshot = self._snapshots.latest_for_account(account_id)
        if snapshot is None:
            raise SnapshotNotFoundError(f"no snapshot for account: {account_id}")
        entries = self._journals.entries_for_account(account_id)
        return reconcile(account, entries, snapshot)

    def _require_account(self, account_id: AccountId) -> Account:
        account = self._accounts.get(account_id)
        if account is None:
            raise AccountNotFoundError(f"account not found: {account_id}")
        return account
