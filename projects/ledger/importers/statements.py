"""Profiles are mapping templates, not claims of bank-certified formats."""

import csv, hashlib, io, json, re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from decimal import Decimal, localcontext
from ofxparse import OfxParser
from backend.ledger import money

PROFILES = {
    "pluggy": {
        "date": "date",
        "description": "description",
        "amount": "amount",
        "id": "id",
        "delimiter": ",",
        "decimal": ".",
        "date_format": "%Y-%m-%d",
    },
    "nubank": {
        "date": "date",
        "description": "title",
        "amount": "amount",
        "delimiter": ",",
        "decimal": ".",
        "date_format": "%Y-%m-%d",
    },
    "santander": {
        "date": "Data",
        "description": "Histórico",
        "amount": "Valor",
        "delimiter": ";",
        "decimal": ",",
        "date_format": "%d/%m/%Y",
    },
    "banco_do_brasil": {
        "date": "Data",
        "description": "Histórico",
        "amount": "Valor",
        "delimiter": ";",
        "decimal": ",",
        "date_format": "%d/%m/%Y",
    },
    "rico": {
        "date": "Data",
        "description": "Descrição",
        "amount": "Valor",
        "delimiter": ";",
        "decimal": ",",
        "date_format": "%d/%m/%Y",
    },
}


def sha(value):
    return hashlib.sha256(value).hexdigest()


class LocalOfxParser(OfxParser):
    @classmethod
    def parseTransaction(cls, transaction):
        for field in ("trnamt", "dtposted", "fitid"):
            if len(transaction.find_all(field)) != 1:
                raise ValueError("OFX contém campo obrigatório ausente ou repetido")
        return super().parseTransaction(transaction)

    @classmethod
    def toDecimal(cls, tag):
        value = tag.contents[0].strip()
        if not re.fullmatch(r"[-+]?[0-9]+(?:\.[0-9]{1,2})?", value):
            raise ValueError(
                "Formato monetário OFX deve usar ponto, sem inferência de locale"
            )
        return Decimal(value)

    @classmethod
    def parseOfxDateTime(cls, value):
        # Preserve the bank's civil date and an aware source timestamp.
        match = re.fullmatch(
            r"(?P<base>[0-9]{8}(?:[0-9]{6})?)(?:\.(?P<fraction>[0-9]{1,6}))?(?:\[(?P<offset>[-+]?[0-9]{1,2}(?:\.[0-9]{1,4})?)(?::[^\[\]\r\n]{0,12})?\])?",
            value,
        )
        if not match:
            raise ValueError("Timestamp OFX inválido")
        base = match.group("base")
        dt = (
            datetime.strptime(base[:14], "%Y%m%d%H%M%S")
            if len(base) >= 14
            else datetime.strptime(base[:8], "%Y%m%d")
        )
        with localcontext() as ctx:
            ctx.prec = 40
            tz = (
                timezone(timedelta(seconds=int(Decimal(match.group("offset")) * 3600)))
                if match.group("offset")
                else ZoneInfo("America/Sao_Paulo")
            )
        fraction = int((match.group("fraction") or "").ljust(6, "0"))
        return dt.replace(tzinfo=tz, microsecond=fraction)


def checked_description(value):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 500:
        raise ValueError("Descrição deve ter entre 1 e 500 caracteres; sem truncamento")
    return value.strip()


def parse(raw, fmt, mapping):
    if len(raw) > 5 * 1024 * 1024 or not raw or b"\x00" in raw:
        raise ValueError(
            "Arquivo vazio, binário/UTF-16 não suportado ou maior que 5 MiB"
        )
    if fmt == "ofx":
        if re.search(rb"<!\s*(DOCTYPE|ENTITY)", raw, re.I):
            raise ValueError("Declarações XML externas não permitidas")
        try:
            doc = LocalOfxParser.parse(io.BytesIO(raw), fail_fast=True)
            if len(doc.accounts) != 1:
                raise ValueError("Importe um extrato de uma conta por vez")
            statement = doc.accounts[0].statement
            if not hasattr(statement, "transactions"):
                raise ValueError("OFX de posições não suportado; use extrato de caixa")
            if getattr(statement, "discarded_entries", []):
                raise ValueError("OFX contém transações descartadas")
            if len(re.findall(rb"<STMTTRN\s*>", raw, re.I)) != len(
                statement.transactions
            ):
                raise ValueError(
                    "Quantidade de transações OFX não preservada pelo parser"
                )
            currency = statement.currency.upper()
            if currency != "BRL":
                raise ValueError("Somente BRL é suportado")
            normalized = []
            for t in statement.transactions:
                if len(normalized) >= 20000:
                    raise ValueError("OFX excede 20000 transações")
                normalized.append(
                    {
                        "date": t.date.date(),
                        "description": checked_description(t.memo or t.payee or ""),
                        "amount": money(t.amount),
                        "external_id": t.id.strip() if t.id else None,
                        "currency": currency,
                        "source": {
                            "id": t.id,
                            "memo": t.memo,
                            "date": t.date.isoformat(),
                            "amount": str(t.amount),
                            "source_account": {
                                "account_id": doc.accounts[0].account_id,
                                "routing_number": doc.accounts[0].routing_number,
                                "account_type": doc.accounts[0].account_type,
                            },
                        },
                    }
                )
        except Exception as exc:
            raise ValueError(
                "OFX inválido ou não suportado; revise o arquivo de origem"
            ) from exc
        yield from normalized
    elif fmt == "csv":
        allowed = {
            "date",
            "description",
            "amount",
            "delimiter",
            "decimal",
            "date_format",
            "id",
            "sign",
            "currency",
        }
        if (
            not isinstance(mapping, dict)
            or set(mapping) - allowed
            or any(
                not isinstance(v, str) or not v or len(v) > 120
                for v in mapping.values()
            )
        ):
            raise ValueError("Mapeamento inválido ou com campos desconhecidos")
        if not all(k in mapping for k in ("date", "description", "amount")):
            raise ValueError("Mapeamento incompleto")
        if (
            len(mapping.get("delimiter", ";")) != 1
            or mapping.get("delimiter", ";") in '\r\n\x00"'
            or mapping.get("decimal", ",") not in {".", ","}
        ):
            raise ValueError("Separador inválido ou decimal diferente de ponto/vírgula")
        if (
            mapping.get("sign", "1") not in {"1", "-1"}
            or mapping.get("currency", "BRL") != "BRL"
        ):
            raise ValueError("sign deve ser 1 ou -1; moeda deve ser BRL")
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252")
        reader = csv.DictReader(
            io.StringIO(text), delimiter=mapping.get("delimiter", ";"), strict=True
        )
        fields = reader.fieldnames
        required = [mapping[k] for k in ("date", "description", "amount")]
        if mapping.get("id"):
            required.append(mapping["id"])
        if (
            not fields
            or len(set(fields)) != len(fields)
            or any(not f.strip() for f in fields)
            or not set(required) <= set(fields)
            or len(set(required)) != len(required)
        ):
            raise ValueError("Colunas ausentes, repetidas ou mapeadas de forma ambígua")
        decimal = mapping.get("decimal", ",")
        number_pattern = (
            r"[-+]?(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+)(?:,[0-9]{1,2})?"
            if decimal == ","
            else r"[-+]?[0-9]+(?:\.[0-9]{1,2})?"
        )
        for number, row in enumerate(reader, 2):
            try:
                if None in row or any(v is None for v in row.values()):
                    raise ValueError("Quantidade de colunas difere do cabeçalho")
                value = row[mapping["amount"]].strip()
                if not re.fullmatch(number_pattern, value):
                    raise ValueError(
                        "Formato monetário incompatível com o perfil; não houve conversão"
                    )
                if decimal == ",":
                    value = value.replace(".", "").replace(",", ".")
                external_id = row[mapping["id"]].strip() if mapping.get("id") else None
                if mapping.get("id") and not external_id:
                    raise ValueError("Identificador configurado está vazio")
                yield {
                    "date": datetime.strptime(
                        row[mapping["date"]].strip(),
                        mapping.get("date_format", "%d/%m/%Y"),
                    ).date(),
                    "description": checked_description(row[mapping["description"]]),
                    "amount": money(value) * int(mapping.get("sign", "1")),
                    "external_id": external_id,
                    "currency": mapping.get("currency", "BRL"),
                    "source": row,
                }
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError(
                    f"Linha {number}: entrada incompatível com o mapeamento"
                ) from exc
    else:
        raise ValueError("Formato deve ser csv ou ofx")
