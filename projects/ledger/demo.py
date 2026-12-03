"""Reproducible fictional import -> review -> ledger demonstration; no network/files."""
from datetime import date
import json
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from backend.db import make_engine, FinancialSession
from backend.models import Account, StatementRow
from backend.import_service import ingest, reconcile
from backend.ledger import post, balance, formatted
from importers.statements import PROFILES


def run_demo():
    engine = make_engine('sqlite:///:memory:')
    with engine.begin() as connection:
        config = Config('alembic.ini')
        config.attributes['connection'] = connection
        command.upgrade(config, 'head')
    with FinancialSession(engine) as session:
        with session.begin():
            session.add_all([Account(id=k, name='Fictício: '+k, kind=k, currency='BRL', credit_limit=0)
                             for k in ('checking', 'income', 'expense')])
            session.flush()
            raw = b'date,title,amount\n2026-11-01,Receita ficticia,1000.00\n2026-11-02,Despesa ficticia,-25.30\n'
            imported = ingest(session, 'checking', raw, 'synthetic.csv', 'csv', 'nubank', PROFILES['nubank'])
            before = balance(session, 'checking')
            for row in session.scalars(select(StatementRow).order_by(StatementRow.date)):
                kind = 'income' if row.amount > 0 else 'expense'
                journal = post(session, key='demo-'+str(row.date), date=row.date, description='Demonstração fictícia',
                               kind=kind, lines=[('checking', row.amount), (kind, -row.amount)])
                reconcile(session, row.id, journal.id)
            result = {'data': 'synthetic only', 'imported_rows': imported['inserted'],
                      'balance_before_review': formatted(before),
                      'balance_after_review': formatted(balance(session, 'checking')),
                      'reimport_detected': ingest(session, 'checking', raw, 'synthetic.csv', 'csv', 'nubank', PROFILES['nubank'])['repeated']}
    engine.dispose()
    return result


if __name__ == '__main__':
    print(json.dumps(run_demo(), ensure_ascii=False, indent=2))
