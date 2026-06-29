"""エンジン / セッションの生成。"""

from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from acxledger.infrastructure.db.models import Base

DEFAULT_DATABASE_URL = "sqlite:///acxledger.db"


def create_db_engine(url: str = DEFAULT_DATABASE_URL, *, echo: bool = False) -> Engine:
    """データベースエンジンを生成する。"""
    return create_engine(url, echo=echo)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """セッションファクトリを生成する。"""
    return sessionmaker(bind=engine)


def create_all(engine: Engine) -> None:
    """全テーブルを作成する（dev / テスト用。本番は Alembic を使う）。"""
    Base.metadata.create_all(engine)
