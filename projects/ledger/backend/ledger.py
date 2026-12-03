from decimal import Decimal, DecimalException, localcontext
import re
from sqlalchemy import select, func
from .models import Account, Audit, Category, Journal, Posting

ASSETS = {"checking", "investment"}
DEBTS = {"card", "liability"}


def money(value):
    if isinstance(value, (float, bool)):
        raise ValueError("Envie dinheiro como texto decimal, nunca float")
    if isinstance(value, str) and (
        len(value) > 64 or not re.fullmatch(r"[-+]?[0-9]+(?:\.[0-9]+)?", value)
    ):
        raise ValueError(
            "Informe valor decimal com ponto e dígitos, sem expoente ou separadores"
        )
    try:
        d = Decimal(value)
    except (DecimalException, TypeError):
        raise ValueError("Valor monetário inválido")
    with localcontext() as ctx:
        ctx.prec = 40
        if (
            not d.is_finite()
            or d.copy_abs() > Decimal("999999999999.99")
            or d != d.quantize(Decimal(".01"))
        ):
            raise ValueError("Valor fora do limite ou com mais de duas casas decimais")
        return int(d * 100)


def formatted(cents):
    if isinstance(cents, (float, bool)) or int(cents) != cents:
        raise ValueError("Saldo deve ser inteiro em centavos")
    cents = int(cents)
    whole, fraction = divmod(abs(cents), 100)
    return f"{'-' if cents < 0 else ''}{whole}.{fraction:02d}"


def audit(s, action, entity, detail):
    s.add(Audit(action=action, entity_id=entity, detail=detail))


def balance(s, account_id, until=None):
    q = (
        select(func.coalesce(func.sum(Posting.amount), 0))
        .join(Journal, Journal.id == Posting.journal_id)
        .where(Posting.account_id == account_id, Journal.sealed.is_(True))
    )
    if until:
        q = q.where(Journal.date <= until)
    return int(s.scalar(q))


def post(s, *, key, date, description, kind, lines, category_id=None, reversal_of=None):
    if (
        not isinstance(key, str)
        or not key.strip()
        or len(key) > 128
        or not isinstance(description, str)
        or not description.strip()
        or len(description) > 500
    ):
        raise ValueError("Chave ou descrição fora dos limites do livro")
    if any(type(v) is not int or abs(v) > 99999999999999 for _, v in lines):
        raise ValueError("Partidas exigem centavos inteiros dentro do limite")
    if (
        not 2 <= len(lines) <= 100
        or sum(v for _, v in lines) != 0
        or any(v == 0 for _, v in lines)
    ):
        raise ValueError("Partidas devem ser não nulas e somar zero")
    if len({a for a, _ in lines}) != len(lines):
        raise ValueError("Conta repetida no lançamento")
    accounts = [s.get(Account, a) for a, _ in lines]
    if any(a is None for a in accounts):
        raise ValueError("Conta inexistente")
    if len({a.currency for a in accounts}) != 1:
        raise ValueError("Moedas diferentes exigem módulo de câmbio")
    kinds = {a.kind for a in accounts}
    if kind not in {"income", "expense", "transfer", "adjustment", "reversal"}:
        raise ValueError("Tipo inválido")
    if kind == "transfer" and (not kinds <= ASSETS | DEBTS or category_id):
        raise ValueError("Transferência exige contas patrimoniais e nenhuma categoria")
    if kind == "expense" and ("expense" not in kinds or "income" in kinds):
        raise ValueError("Despesa exige contrapartida de despesa")
    if kind == "income" and ("income" not in kinds or "expense" in kinds):
        raise ValueError("Receita exige contrapartida de receita")
    if kind in {"income", "expense"}:
        if not kinds <= ASSETS | DEBTS | {kind}:
            raise ValueError("Contrapartida deve ser financeira")
        for a, (_, amount) in zip(accounts, lines):
            if a.kind == kind and (
                (kind == "expense" and amount < 0) or (kind == "income" and amount > 0)
            ):
                raise ValueError("Use estorno para reverter receita ou despesa")
    if kind == "adjustment" and (
        "equity" not in kinds or kinds & {"income", "expense"}
    ):
        raise ValueError("Ajuste exige patrimônio e contas patrimoniais")
    if category_id:
        category = s.get(Category, category_id)
        if not category or category.kind != kind:
            raise ValueError("Categoria incompatível")
    if kind == "reversal" and not reversal_of:
        raise ValueError("Use a operação de estorno")
    if kind == "reversal":
        original = s.scalar(
            select(Journal).where(Journal.id == reversal_of).with_for_update()
        )
        expected = sorted(
            (p.account_id, -p.amount)
            for p in s.scalars(select(Posting).where(Posting.journal_id == reversal_of))
        )
        if (
            not original
            or original.reversal_of
            or not original.sealed
            or date < original.date
            or category_id
            or sorted(lines) != expected
        ):
            raise ValueError(
                "Estorno deve inverter integralmente um lançamento selado original"
            )
    existing = s.scalar(select(Journal).where(Journal.key == key))
    if existing:
        old = sorted(
            s.execute(
                select(Posting.account_id, Posting.amount).where(
                    Posting.journal_id == existing.id
                )
            ).all()
        )
        if (
            existing.date,
            existing.description,
            existing.kind,
            existing.category_id,
            existing.reversal_of,
            old,
        ) != (date, description, kind, category_id, reversal_of, sorted(lines)):
            raise ValueError("Chave de idempotência já usada com outro conteúdo")
        return existing
    j = Journal(
        key=key,
        date=date,
        description=description,
        kind=kind,
        category_id=category_id,
        reversal_of=reversal_of,
    )
    s.add(j)
    s.flush()
    s.add_all([Posting(journal_id=j.id, account_id=a, amount=v) for a, v in lines])
    audit(s, "journal.posted", j.id, description)
    s.flush()
    j.sealed = True
    s.flush()
    return j


def reverse(s, journal_id, date, key):
    j = s.scalar(select(Journal).where(Journal.id == journal_id).with_for_update())
    if not j:
        raise ValueError("Lançamento inexistente")
    if date < j.date:
        raise ValueError("Estorno anterior ao lançamento")
    if j.reversal_of:
        raise ValueError("Não estornar um estorno; crie lançamento corrigido")
    lines = [
        (p.account_id, -p.amount)
        for p in s.scalars(select(Posting).where(Posting.journal_id == j.id))
    ]
    return post(
        s,
        key=key,
        date=date,
        description=(
            ("Estorno: " + j.description)
            if len(j.description) <= 491
            else "Estorno do lançamento " + j.id
        ),
        kind="reversal",
        lines=lines,
        reversal_of=j.id,
    )
