"""Explicit transactions and commit guards for the local financial ledger."""

from pathlib import Path
from sqlalchemy import create_engine, event, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session as SASession, sessionmaker
from .models import Journal



def make_engine(url):
    backend = make_url(url).get_backend_name()
    if backend not in {"sqlite", "postgresql"}:
        raise ValueError("Banco não suportado; use SQLite ou PostgreSQL")
    sqlite = backend == "sqlite"
    engine = create_engine(
        url,
        hide_parameters=True,
        **(
            {"connect_args": {"timeout": 15, "check_same_thread": False}}
            if sqlite
            else {"isolation_level": "SERIALIZABLE"}
        )
    )
    if sqlite:

        @event.listens_for(engine, "connect")
        def configure(connection, _):
            connection.isolation_level = None
            connection.execute("PRAGMA foreign_keys=ON")

        @event.listens_for(engine, "begin")
        def begin(connection):
            connection.exec_driver_sql("BEGIN IMMEDIATE")

    return engine


class FinancialSession(SASession):
    pass


@event.listens_for(FinancialSession, "before_commit")
def require_sealed(s):
    s.flush()
    if s.scalar(select(Journal.id).where(Journal.sealed.is_(False)).limit(1)):
        raise ValueError("Livro contém lançamento não selado; transação cancelada")


engine = make_engine("sqlite:///:memory:")
Session = sessionmaker(engine, class_=FinancialSession, expire_on_commit=False)


def session():
    with Session() as s:
        with s.begin():
            yield s
