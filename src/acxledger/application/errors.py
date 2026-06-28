"""application 層の例外。"""

from __future__ import annotations


class LedgerError(Exception):
    """acxledger のアプリケーション層エラーの基底。"""


class DuplicateAccountError(LedgerError):
    """既に存在する口座を再登録しようとした。"""


class AccountNotFoundError(LedgerError):
    """指定 ID の口座が存在しない。"""


class UnknownAccountError(LedgerError):
    """仕訳の Entry が未登録の口座を参照している。"""


class SnapshotNotFoundError(LedgerError):
    """照合対象の口座にスナップショットが1件もない。"""
