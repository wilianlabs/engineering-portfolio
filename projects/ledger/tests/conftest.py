import pytest
from alembic.config import Config
from alembic import command
from backend.db import make_engine, FinancialSession as Session
from pathlib import Path
from backend.models import Account


@pytest.fixture
def db(tmp_path):
    engine = make_engine("sqlite:///" + str(tmp_path / "test.db"))
    with engine.begin() as c:
        config = Config("alembic.ini")
        config.attributes["connection"] = c
        command.upgrade(config, "head")
    with Session(engine, expire_on_commit=False) as s:
        with s.begin():
            for kind in [
                "checking",
                "investment",
                "card",
                "liability",
                "income",
                "expense",
                "equity",
            ]:
                s.add(
                    Account(
                        id=kind,
                        name=kind,
                        kind=kind,
                        currency="BRL",
                        credit_limit=100000 if kind == "card" else 0,
                    )
                )
        yield s
    engine.dispose()
