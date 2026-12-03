"""BC-002: fail-closed validation and persistent ledger guards; never rewrite history."""

from pathlib import Path
from alembic import op
from sqlalchemy import text

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    # Refuse to bless corrupt legacy history. Repair needs a separate reviewed procedure.
    checks = [
        "SELECT id FROM journals WHERE NOT sealed LIMIT 1",
        "SELECT journal_id FROM postings GROUP BY journal_id HAVING sum(amount)<>0 OR count(*)<2 LIMIT 1",
        "SELECT journal_id FROM postings GROUP BY journal_id,account_id HAVING count(*)>1 LIMIT 1",
        "SELECT id FROM postings WHERE amount=0 OR amount>99999999999999 OR amount < -99999999999999 LIMIT 1",
        "SELECT p.journal_id FROM postings p JOIN accounts a ON a.id=p.account_id GROUP BY p.journal_id HAVING count(DISTINCT a.currency)>1 LIMIT 1",
        """SELECT r.id FROM statement_rows r WHERE r.journal_id IS NOT NULL AND NOT EXISTS
           (SELECT 1 FROM postings p JOIN journals j ON j.id=p.journal_id WHERE j.sealed AND p.journal_id=r.journal_id AND p.account_id=r.account_id AND p.amount=r.amount) LIMIT 1""",
    ]
    if connection.dialect.name == "sqlite":
        checks.append("SELECT id FROM postings WHERE typeof(amount)<>'integer' LIMIT 1")
    if any(connection.execute(text(q)).first() for q in checks):
        raise RuntimeError(
            "BC-002: inconsistência legada; migração cancelada sem reescrever dados"
        )
    source = Path(__file__).parents[1] / f"002_{connection.dialect.name}.sql"
    for statement in source.read_text(encoding="utf-8").split("\n-- statement --\n"):
        if statement.strip():
            op.execute(statement)


def downgrade():
    raise RuntimeError(
        "Remoção de proteções financeiras bloqueada; restaure backup revisado"
    )
