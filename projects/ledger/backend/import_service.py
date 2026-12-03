import csv, json
from itertools import islice
from sqlalchemy import select
from .models import Account, ImportBatch, StatementRow, Posting, Journal
from .ledger import audit, post
from importers.statements import parse, sha


def ingest(s, account_id, raw, filename, fmt, profile, mapping):
    account = s.get(Account, account_id)
    if not account or account.kind not in {
        "checking",
        "investment",
        "card",
        "liability",
    }:
        raise ValueError("Conta financeira inválida")
    digest = sha(raw)
    old = s.scalar(
        select(ImportBatch).where(
            ImportBatch.account_id == account_id, ImportBatch.digest == digest
        )
    )
    if old:
        if json.loads(old.mapping) != mapping or old.profile != profile:
            raise ValueError(
                "Arquivo já importado com outro perfil/mapeamento; nenhuma alteração aplicada"
            )
        return {"batch_id": old.id, "repeated": True, "inserted": 0, "duplicates": 0}
    try:
        rows = list(islice(parse(raw, fmt, mapping), 20001))
    except csv.Error as exc:
        raise ValueError("CSV inválido: revise aspas e separadores") from exc
    if not rows or len(rows) > 20000:
        raise ValueError("Extrato deve ter entre 1 e 20000 linhas")
    batch = ImportBatch(
        account_id=account_id,
        digest=digest,
        filename=filename,
        raw=raw,
        profile=profile,
        mapping=json.dumps(mapping),
    )
    s.add(batch)
    s.flush()
    inserted = duplicates = 0
    occurrences = {}
    for row in rows:
        if row["currency"] != account.currency:
            raise ValueError("Moeda do extrato difere da conta")
        # Statement sign: positive increases asset; card positive means payment/credit.
        base = f"{row['date']}|{row['amount']}|{row['description']}"
        occurrences[base] = occurrences.get(base, 0) + 1
        identity = (
            "id:" + row["external_id"]
            if row["external_id"]
            else f"row:{base}|{occurrences[base]}"
        )
        fingerprint = sha(identity.encode())
        prior = s.scalar(
            select(StatementRow).where(
                StatementRow.account_id == account_id,
                StatementRow.fingerprint == fingerprint,
            )
        )
        if prior:
            if (prior.date, prior.amount, prior.description) != (
                row["date"],
                row["amount"],
                row["description"],
            ):
                raise ValueError("ID de origem reutilizado com conteúdo divergente")
            if not row["external_id"] and prior.batch_id != batch.id:
                raise ValueError(
                    "Sobreposição sem ID de origem: duplicidade incerta; lote cancelado para revisão"
                )
            duplicates += 1
            continue
        s.add(
            StatementRow(
                batch_id=batch.id,
                account_id=account_id,
                fingerprint=fingerprint,
                date=row["date"],
                description=row["description"],
                amount=row["amount"],
                source=json.dumps(row["source"], ensure_ascii=False),
                duplicate_candidate=not bool(row["external_id"]),
            )
        )
        s.flush()
        inserted += 1
    audit(
        s, "statement.imported", batch.id, f"{inserted} novas; {duplicates} repetidas"
    )
    return {
        "batch_id": batch.id,
        "repeated": False,
        "inserted": inserted,
        "duplicates": duplicates,
    }


def reconcile(s, row_id, journal_id):
    row = s.scalar(
        select(StatementRow).where(StatementRow.id == row_id).with_for_update()
    )
    if not row:
        raise ValueError("Linha inexistente")
    if row.journal_id:
        if row.journal_id == journal_id:
            return row
        raise ValueError("Linha já conciliada")
    j = s.scalar(select(Journal).where(Journal.id == journal_id).with_for_update())
    p = s.scalar(
        select(Posting).where(
            Posting.journal_id == journal_id, Posting.account_id == row.account_id
        )
    )
    if not j or not j.sealed or not p or p.amount != row.amount:
        raise ValueError("Valor e conta devem coincidir")
    if s.scalar(
        select(StatementRow).where(
            StatementRow.journal_id == journal_id,
            StatementRow.account_id == row.account_id,
        )
    ):
        raise ValueError("Partida já conciliada")
    if s.scalar(select(Journal).where(Journal.reversal_of == journal_id)):
        raise ValueError("Lançamento estornado")
    row.journal_id = journal_id
    audit(
        s,
        "statement.reconciled",
        row.id,
        f"{journal_id}; data extrato {row.date}; data livro {j.date}",
    )
    return row
