"""BC-001 frozen baseline schema and immutable-ledger guards."""

from pathlib import Path
from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    dialect = op.get_bind().dialect.name
    root = Path(__file__).parents[1]
    # Each statement is delimited independently; PostgreSQL functions contain semicolons.
    for statement in (
        (root / f"001_{dialect}.sql")
        .read_text(encoding="utf-8")
        .split("\n-- statement --\n")
    ):
        if statement.strip():
            op.execute(statement)


def downgrade():
    raise RuntimeError(
        "Downgrade financeiro destrutivo bloqueado. Restaure backup revisado."
    )
