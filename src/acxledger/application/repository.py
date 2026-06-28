"""リポジトリの抽象（Protocol）。

ドメインオブジェクトの永続化・取得の境界を定義する。具体実装（in-memory / SQLite
など）は infrastructure 層が担い、application 層はこの Protocol にのみ依存する
（依存方向: infrastructure → application → domain）。
"""

from __future__ import annotations

from typing import Protocol

from acxledger.domain import (
    Account,
    AccountId,
    Entry,
    Journal,
    Snapshot,
    TransactionId,
)


class AccountRepository(Protocol):
    """勘定科目（口座）の保管庫。"""

    def add(self, account: Account) -> None:
        """口座を保存する。同一 ID が既存なら上書きする。"""
        ...

    def get(self, account_id: AccountId) -> Account | None:
        """ID で口座を取得する。存在しなければ None を返す。"""
        ...

    def list_all(self) -> list[Account]:
        """登録済みの全口座を返す。"""
        ...


class JournalRepository(Protocol):
    """仕訳（Journal 集約）の保管庫。"""

    def add(self, journal: Journal) -> None:
        """仕訳を保存する。同一 transaction.id が既存なら上書きする。"""
        ...

    def get(self, transaction_id: TransactionId) -> Journal | None:
        """取引 ID で仕訳を取得する。存在しなければ None を返す。"""
        ...

    def list_all(self) -> list[Journal]:
        """登録済みの全仕訳を返す。"""
        ...

    def entries_for_account(self, account_id: AccountId) -> list[Entry]:
        """指定口座に属する全 Entry を返す（残高計算・照合に利用）。"""
        ...


class SnapshotRepository(Protocol):
    """実測残高スナップショットの保管庫。"""

    def add(self, snapshot: Snapshot) -> None:
        """スナップショットを保存する（追記）。"""
        ...

    def list_for_account(self, account_id: AccountId) -> list[Snapshot]:
        """指定口座の全スナップショットを返す。"""
        ...

    def latest_for_account(self, account_id: AccountId) -> Snapshot | None:
        """指定口座の最新（measured_at 最大）スナップショットを返す。"""
        ...
