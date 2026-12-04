"""Notas em ordem 1.0.0: importação local de anexos XML de demonstração."""
import argparse
import csv
import hashlib
import html
import json
import re
import sqlite3
from datetime import datetime
from decimal import Decimal
from email import policy
from email.parser import BytesParser
from pathlib import Path

from defusedxml.ElementTree import fromstring

VERSION = '1.0.0'
MAX_EMAIL = 2_000_000
MAX_XML = 256_000
NS = {'n': 'http://www.portalfiscal.inf.br/nfe'}


def open_db(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript('''
      CREATE TABLE IF NOT EXISTS invoices(
        key TEXT PRIMARY KEY, number TEXT NOT NULL, issued TEXT NOT NULL,
        issuer TEXT NOT NULL, recipient TEXT NOT NULL, cents INTEGER NOT NULL,
        digest TEXT NOT NULL, source TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY, time TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        source TEXT NOT NULL, attachment TEXT NOT NULL, status TEXT NOT NULL,
        detail TEXT NOT NULL);
    ''')
    return db


def parse_invoice(payload):
    if len(payload) > MAX_XML:
        raise ValueError('XML excede 256 KB.')
    root = fromstring(payload, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    if root.tag != '{'+NS['n']+'}nfeProc':
        raise ValueError('Raiz/namespace fora do formato demonstrativo NFe.')
    infos = root.findall('n:NFe/n:infNFe', NS)
    if len(infos) != 1:
        raise ValueError('Esperado exatamente um infNFe.')
    info = infos[0]

    def field(path):
        matches = info.findall(path, NS)
        if len(matches) != 1 or not matches[0].text or not matches[0].text.strip():
            raise ValueError('Campo obrigatório ausente ou repetido: '+path)
        value = matches[0].text.strip()
        if len(value) > 250:
            raise ValueError('Campo textual excede 250 caracteres.')
        return value

    key = info.get('Id', '')
    if not re.fullmatch(r'NFe\d{44}', key):
        raise ValueError('Identificador deve conter NFe e 44 dígitos.')
    if field('n:ide/n:tpAmb') != '2':
        raise ValueError('Somente XML de ambiente de teste (tpAmb=2).')
    number = field('n:ide/n:nNF')
    if not re.fullmatch(r'\d{1,9}', number):
        raise ValueError('Número de nota inválido.')
    issued = field('n:ide/n:dhEmi')
    try:
        date = datetime.fromisoformat(issued)
    except ValueError as exc:
        raise ValueError('Data de emissão inválida.') from exc
    if date.tzinfo is None:
        raise ValueError('Data deve incluir fuso horário.')
    total = field('n:total/n:ICMSTot/n:vNF')
    if not re.fullmatch(r'\d{1,10}\.\d{2}', total):
        raise ValueError('Total deve ser não negativo, com ponto e dois decimais.')
    result = {'key': key[3:], 'number': number, 'issued': date.isoformat(),
              'issuer': field('n:emit/n:xNome'), 'recipient': field('n:dest/n:xNome'),
              'cents': int(Decimal(total) * 100)}
    result['digest'] = hashlib.sha256(json.dumps(result, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return result


def record(db, source, attachment, status, detail):
    db.execute('INSERT INTO events(source,attachment,status,detail) VALUES(?,?,?,?)',
               (source, attachment, status, detail[:1000]))


def process_email(db, path):
    path = Path(path)
    source = path.name
    # A transação engloba todas as notas e registros deste e-mail.
    with db:
        db.execute('BEGIN IMMEDIATE')
        if path.stat().st_size > MAX_EMAIL:
            record(db, source, '', 'FALHA', 'E-mail excede 2 MB.')
            return
        message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
        if message.defects:
            record(db, source, '', 'FALHA', 'Estrutura MIME inválida.')
            return
        found = False
        for index, part in enumerate(message.walk()):
            if part.is_multipart() or part.get_content_disposition() != 'attachment':
                continue
            found = True
            # Nome é apenas rótulo de auditoria: nunca vira caminho de gravação.
            name = (part.get_filename() or f'anexo-{index}')[:200]
            if not name.lower().endswith('.xml'):
                record(db, source, name, 'IGNORADO', 'Anexo não XML; sem OCR neste escopo.')
                continue
            try:
                if part.defects:
                    raise ValueError('Anexo MIME inválido.')
                invoice = parse_invoice(part.get_payload(decode=True) or b'')
                if part.defects:
                    raise ValueError('Codificação do anexo inválida.')
                previous = db.execute('SELECT digest FROM invoices WHERE key=?', (invoice['key'],)).fetchone()
                if previous:
                    status = 'DUPLICADO' if previous['digest'] == invoice['digest'] else 'CONFLITO'
                    record(db, source, name, status, 'Mesma chave; original preservado.')
                    continue
                db.execute('INSERT INTO invoices VALUES(:key,:number,:issued,:issuer,:recipient,:cents,:digest,:source)',
                           {**invoice, 'source': source})
                record(db, source, name, 'IMPORTADO', invoice['key'])
            except Exception as exc:
                # Falha de banco/disco deve abortar a transação, não ser mascarada.
                if isinstance(exc, (sqlite3.Error, OSError, MemoryError)):
                    raise
                record(db, source, name, 'FALHA', type(exc).__name__+': '+str(exc))
        if not found:
            record(db, source, '', 'IGNORADO', 'Sem anexos.')


def safe_cell(value):
    text = str(value)
    return "'"+text if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')) else text


def export_report(db, destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    invoices = [dict(r) for r in db.execute('SELECT * FROM invoices ORDER BY issued,key')]
    events = [dict(r) for r in db.execute('SELECT * FROM events ORDER BY id')]
    columns = ['key', 'number', 'issued', 'issuer', 'recipient', 'total_brl', 'source']
    with (destination/'notas.csv').open('x', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=columns, delimiter=';')
        writer.writeheader()
        for row in invoices:
            row['total_brl'] = f"{row['cents']//100},{row['cents']%100:02d}"
            writer.writerow({key: safe_cell(row[key]) for key in columns})
    (destination/'eventos.json').write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
    counts = {status: sum(e['status'] == status for e in events)
              for status in ['IMPORTADO', 'DUPLICADO', 'CONFLITO', 'FALHA', 'IGNORADO']}
    rows = ''.join('<tr>'+''.join('<td>'+html.escape(str(e[k]))+'</td>'
                   for k in ['source','attachment','status','detail'])+'</tr>' for e in events)
    (destination/'relatorio.html').write_text('''<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Notas em ordem · Auditoria</title>
<style>body{font:17px system-ui;background:#f4f5ef;color:#173b36;max-width:1100px;margin:40px auto;padding:20px}h1{font-size:44px}table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #bac9c4;overflow-wrap:anywhere}a{color:#075a52}.scroll{overflow:auto}p{line-height:1.6}</style>
<p>NOTAS EM ORDEM · DEMONSTRAÇÃO LOCAL</p><h1>Anexos revisados. Originais preservados.</h1>
<p>XML sintético em ambiente de teste. Sem autenticação fiscal ou consulta à SEFAZ.</p>
<p>'''+html.escape(' · '.join(f'{k}: {v}' for k,v in counts.items()))+'''</p>
<p><a href="notas.csv" download>Baixar planilha CSV</a> · <a href="eventos.json">Consultar auditoria JSON</a></p>
<div class="scroll"><table><caption>Histórico de processamento acumulado</caption><thead><tr><th>E-mail</th><th>Anexo</th><th>Estado</th><th>Detalhe</th></tr></thead><tbody>'''+rows+'''</tbody></table></div></html>''', encoding='utf-8')
    return {'notes': len(invoices), 'events': counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inbox', type=Path)
    parser.add_argument('--db', type=Path, default=Path('data/invoices.sqlite'))
    parser.add_argument('--out', type=Path, required=True, help='Nova pasta; não sobrescreve exportações.')
    args = parser.parse_args()
    if not args.inbox.is_dir():
        parser.error('Pasta de e-mails inexistente.')
    if args.out.exists():
        parser.error('Escolha uma nova pasta de saída para preservar resultados anteriores.')
    with open_db(args.db) as db:
        for path in sorted(args.inbox.glob('*.eml')):
            process_email(db, path)
        print(json.dumps(export_report(db, args.out), ensure_ascii=False))


if __name__ == '__main__':
    main()
