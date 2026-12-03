from datetime import date
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from backend.ledger import money, balance, post, reverse
from backend.models import Journal, StatementRow, Audit
from backend.import_service import ingest, reconcile
from importers.statements import PROFILES, parse

D = date(2026, 10, 24)


def entry(db, key, kind, lines):
    return post(db, key=key, date=D, description=key, kind=kind, lines=lines)


@pytest.mark.parametrize(
    "value", [0.1, "1.001", "NaN", "Infinity", "1000000000000.00", "1e999999", True]
)
def test_money_rejects(db, value):
    with pytest.raises(ValueError):
        money(value)


def test_decimal_exact(db):
    assert money("0.10") + money("0.20") == 30
    assert money("-123.45") == -12345


def test_balanced_and_idempotent(db):
    j = entry(db, "a", "income", [("checking", 100), ("income", -100)])
    assert entry(db, "a", "income", [("checking", 100), ("income", -100)]).id == j.id
    assert balance(db, "checking") == 100
    with pytest.raises(ValueError):
        entry(db, "a", "income", [("checking", 200), ("income", -200)])
    with pytest.raises(ValueError):
        entry(db, "b", "income", [("checking", 200), ("income", -100)])


def test_own_transfer_and_card_no_double_expense(db):
    entry(db, "salary", "income", [("checking", 100000), ("income", -100000)])
    entry(db, "invest", "transfer", [("investment", 20000), ("checking", -20000)])
    entry(db, "purchase", "expense", [("expense", 15000), ("card", -15000)])
    entry(db, "payment", "transfer", [("card", 15000), ("checking", -15000)])
    assert balance(db, "expense") == 15000
    assert balance(db, "income") == -100000
    assert balance(db, "card") == 0
    assert balance(db, "checking") + balance(db, "investment") == 85000
    with pytest.raises(ValueError):
        entry(db, "bad", "transfer", [("expense", 100), ("checking", -100)])


def test_reversal_preserves_original(db):
    j = entry(db, "expense", "expense", [("expense", 100), ("checking", -100)])
    reverse(db, j.id, D, "undo")
    assert balance(db, "checking") == 0
    assert db.get(Journal, j.id).description == "expense"
    assert len(list(db.scalars(select(Audit)))) == 2
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            reverse(db, j.id, D, "undo2")


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE journals SET description='tampered'",
        "DELETE FROM journals",
        "UPDATE postings SET amount=999",
        "DELETE FROM audit",
    ],
)
def test_immutable_db_guards(db, sql):
    entry(db, "a", "income", [("checking", 100), ("income", -100)])
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.execute(text(sql))


def ingest_csv(db, raw):
    return ingest(
        db, "checking", raw, "fixture.csv", "csv", "nubank", PROFILES["nubank"]
    )


CSV = b"date,title,amount\n2026-10-24,Compra,-10.00\n2026-10-24,Compra,-10.00\n"


def test_import_duplicate_and_review(db):
    result = ingest_csv(db, CSV)
    assert result["inserted"] == 2
    assert ingest_csv(db, CSV)["repeated"]
    with pytest.raises(ValueError, match="Sobreposição"):
        with db.begin_nested():
            ingest_csv(db, CSV + b"2026-10-24,Outra,-1.00\n")
    rows = list(db.scalars(select(StatementRow)))
    assert len(rows) == 2 and all(r.duplicate_candidate for r in rows)
    assert balance(db, "checking") == 0
    j = entry(db, "review", "expense", [("checking", -1000), ("expense", 1000)])
    reconcile(db, rows[0].id, j.id)
    assert reconcile(db, rows[0].id, j.id).journal_id == j.id
    with pytest.raises(ValueError):
        reconcile(db, rows[1].id, j.id)


def test_match_wrong_value(db):
    ingest_csv(db, CSV)
    row = db.scalar(select(StatementRow))
    j = entry(db, "wrong", "expense", [("checking", -900), ("expense", 900)])
    with pytest.raises(ValueError):
        reconcile(db, row.id, j.id)


def test_csv_localized_and_validation(db):
    raw = "Data;Histórico;Valor\n24/10/2026;Teste;-1.234,56\n".encode()
    assert list(parse(raw, "csv", PROFILES["santander"]))[0]["amount"] == -123456
    with pytest.raises(ValueError):
        list(parse(b"wrong,columns\na,b", "csv", PROFILES["nubank"]))
    with pytest.raises(ValueError):
        list(parse(b"date,title,amount\n2026-10-99,Test,2", "csv", PROFILES["nubank"]))


def test_ofx(db):
    raw = b"""OFXHEADER:100
DATA:OFXSGML
VERSION:102
SECURITY:NONE
ENCODING:USASCII
CHARSET:1252
COMPRESSION:NONE
OLDFILEUID:NONE
NEWFILEUID:NONE

<OFX><SIGNONMSGSRSV1><SONRS><STATUS><CODE>0<SEVERITY>INFO</STATUS><DTSERVER>20261024120000<LANGUAGE>POR</SONRS></SIGNONMSGSRSV1><BANKMSGSRSV1><STMTTRNRS><TRNUID>1<STATUS><CODE>0<SEVERITY>INFO</STATUS><STMTRS><CURDEF>BRL<BANKACCTFROM><BANKID>1<ACCTID>123<ACCTTYPE>CHECKING</BANKACCTFROM><BANKTRANLIST><DTSTART>20261001<DTEND>20261024<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261024120000[-3:BRT]<TRNAMT>-12.34<FITID>unique-1<MEMO>Teste</STMTTRN></BANKTRANLIST><LEDGERBAL><BALAMT>0<DTASOF>20261024</LEDGERBAL></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"""
    r = ingest(db, "checking", raw, "test.ofx", "ofx", "custom", {})
    assert r["inserted"] == 1
    row = db.scalar(select(StatementRow))
    assert row.amount == -1234 and not row.duplicate_candidate
    assert (
        ingest(db, "checking", raw + b"\n", "test2.ofx", "ofx", "custom", {})[
            "duplicates"
        ]
        == 1
    )


def test_external_entities_rejected(db):
    with pytest.raises(ValueError):
        list(parse(b'<!DOCTYPE x SYSTEM "file:///secret">', "ofx", {}))


def test_ofx_civil_date_at_midnight():
    from importers.statements import LocalOfxParser

    dt = LocalOfxParser.parseOfxDateTime("20261024233000[-3:BRT]")
    assert dt.date() == D and dt.isoformat() == "2026-10-24T23:30:00-03:00"
    assert LocalOfxParser.parseOfxDateTime("20261024").tzinfo is not None


def test_sign_for_card_csv():
    mapping = {**PROFILES["nubank"], "sign": "-1"}
    assert (
        list(parse(b"date,title,amount\n2026-10-24,Compra,10.00", "csv", mapping))[0][
            "amount"
        ]
        == -1000
    )


def test_closed_journal_refuses_new_posting(db):
    from backend.models import Posting

    j = entry(db, "a", "income", [("checking", 100), ("income", -100)])
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.add(Posting(journal_id=j.id, account_id="checking", amount=1))
            db.flush()


def test_unbalanced_journal_cannot_seal(db):
    j = Journal(key="bad", date=D, description="bad", kind="adjustment")
    db.add(j)
    db.flush()
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            j.sealed = True
            db.flush()


def test_expense_wrong_sign_rejected(db):
    with pytest.raises(ValueError):
        entry(db, "wrong-sign", "expense", [("expense", -100), ("checking", 100)])


@pytest.mark.parametrize("profile", list(PROFILES))
def test_profile_fixture(profile):
    from pathlib import Path

    rows = list(
        parse(
            Path("tests/fixtures/" + profile + ".csv").read_bytes(),
            "csv",
            PROFILES[profile],
        )
    )
    assert [r["amount"] for r in rows] == [100000, -2530]


def test_bad_csv_mapping(db):
    with pytest.raises(ValueError):
        list(parse(CSV, "csv", {**PROFILES["nubank"], "delimiter": "too long"}))
