"""CSV/TSV review with explicit policies and non-destructive exports. Python 3.12."""
import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

VERSION = '1.0.0'
FIELDS = ['id', 'nome', 'data', 'valor']


def text(value):
    return ' '.join(unicodedata.normalize('NFKC', value).split())


def normalize_date(value, policy):
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            raise ValueError('Data inexistente no calendário.') from None
    match = re.fullmatch(r'(\d{2})/(\d{2})/(\d{4})', value)
    if not match:
        raise ValueError('Data deve ser ISO ou DD/MM/AAAA.')
    day, month, year = map(int, match.groups())
    try:
        parsed = date(year, month, day)
    except ValueError:
        raise ValueError('Data inexistente no calendário.') from None
    if day <= 12 and month <= 12 and day != month and policy == 'review':
        raise ValueError('Data ambígua; confirme a política dia/mês antes de converter.')
    return parsed.isoformat()


def normalize_amount(value, policy):
    pattern = r'-?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{1,2})?' if policy == 'br' else r'-?\d+(?:\.\d{1,2})?'
    if not re.fullmatch(pattern, value) or len(value) > 24:
        raise ValueError('Valor incompatível com a política decimal; não foi arredondado.')
    number = Decimal(value.replace('.', '').replace(',', '.') if policy == 'br' else value)
    if abs(number) > Decimal('999999999999.99'):
        raise ValueError('Valor excede o limite demonstrativo.')
    return format(number.quantize(Decimal('.01')), '.2f')


def safe_cell(value):
    # Preserve text in spreadsheet programs instead of executing formulas.
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value


def csv_output(rows, fields):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fields, lineterminator='\n')
    writer.writerow({key: safe_cell(key) for key in fields})
    for row in rows:
        writer.writerow({key: safe_cell(str(row.get(key, ''))) for key in fields})
    return stream.getvalue()


def preview(source, delimiter=',', date_policy='review', decimal_policy='br'):
    if delimiter not in [',', ';', '\t'] or date_policy not in ['review', 'dmy'] or decimal_policy not in ['br', 'dot']:
        raise ValueError('Política não reconhecida.')
    if not isinstance(source, str) or len(source.encode('utf-8')) > 1_000_000:
        raise ValueError('Importe até 1 MB de CSV/TSV UTF-8.')
    reader = csv.reader(io.StringIO(source.lstrip('\ufeff')), delimiter=delimiter, strict=True)
    try:
        original_headers = next(reader)
        headers = [text(h).lower() for h in original_headers]
    except StopIteration:
        raise ValueError('Arquivo vazio.') from None
    if len(set(headers)) != len(headers) or any(k not in headers for k in FIELDS):
        raise ValueError('Cabeçalhos únicos obrigatórios: id, nome, data, valor.')
    if any(k in headers for k in ['registro', 'estado', 'observacoes']):
        raise ValueError('Cabeçalho usa coluna reservada de saída.')
    seen, output, changes = {}, [], []
    for before, after in zip(original_headers, headers):
        if before != after:
            changes.append({'registro': 1, 'coluna': after, 'antes': before, 'depois': after, 'regra': 'cabecalho_normalizado'})
        if safe_cell(after) != after:
            changes.append({'registro': 1, 'coluna': after, 'antes': after, 'depois': safe_cell(after), 'regra': 'prefixo_seguro_na_exportacao'})
    for index, cells in enumerate(reader, start=2):
        if not cells or not any(cells):
            continue
        if len(output) >= 5000:
            raise ValueError('Limite demonstrativo de 5.000 registros.')
        if len(cells) != len(headers):
            raise ValueError(f'Registro {index}: quantidade de campos diferente do cabeçalho.')
        raw = dict(zip(headers, cells))
        clean = {key: text(value) for key, value in raw.items()}
        clean['id'] = clean['id'].upper()
        clean['nome'] = clean['nome'].title()
        warnings, invalid = [], False
        for key in FIELDS:
            if not clean[key]:
                warnings.append(f'{key}: valor ausente')
                invalid = True
        if clean['id'] and not re.fullmatch(r'[A-Z0-9_-]{1,60}', clean['id']):
            warnings.append('id: use letras, números, hífen ou sublinhado')
            invalid = True
        for key, fn, policy in [('data', normalize_date, date_policy), ('valor', normalize_amount, decimal_policy)]:
            if clean[key]:
                try:
                    clean[key] = fn(clean[key], policy)
                except ValueError as error:
                    warnings.append(f'{key}: {error}')
        state = 'INVALIDO' if invalid else 'REVISAO' if warnings else 'OK'
        if not invalid:
            signature = tuple(clean.get(key, '') for key in headers)
            previous = seen.get(clean['id'])
            if previous:
                state = 'DUPLICADO' if previous == signature else 'CONFLITO'
                warnings.append('Mesmo identificador e conteúdo.' if state == 'DUPLICADO' else 'Mesmo identificador com conteúdo diferente; investigar.')
            else:
                seen[clean['id']] = signature
        for key in headers:
            if raw[key] != clean[key]:
                changes.append({'registro': index, 'coluna': key, 'antes': raw[key], 'depois': clean[key], 'regra': 'normalizacao'})
            if safe_cell(clean[key]) != clean[key]:
                changes.append({'registro': index, 'coluna': key, 'antes': clean[key], 'depois': safe_cell(clean[key]), 'regra': 'prefixo_seguro_na_exportacao'})
        output.append({'registro': index, **clean, 'estado': state, 'observacoes': ' | '.join(warnings)})
    summary = dict(Counter(row['estado'] for row in output))
    return {'version': VERSION, 'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
            'policies': {'delimiter': delimiter, 'date': date_policy, 'decimal': decimal_policy},
            'summary': summary, 'rows': output, 'changes': changes,
            'cleaned_csv': csv_output(output, ['registro', *headers, 'estado', 'observacoes']),
            'changes_csv': csv_output(changes, ['registro', 'coluna', 'antes', 'depois', 'regra'])}


def main():
    parser = argparse.ArgumentParser(description='Prévia e exportação, sem alterar arquivo de origem.')
    parser.add_argument('source', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--delimiter', choices=[',', ';', 'tab'], default=',')
    parser.add_argument('--dates', choices=['review', 'dmy'], default='review')
    parser.add_argument('--decimal', choices=['br', 'dot'], default='br')
    args = parser.parse_args()
    result = preview(args.source.read_text(encoding='utf-8-sig'), '\t' if args.delimiter == 'tab' else args.delimiter, args.dates, args.decimal)
    args.out.mkdir(parents=True, exist_ok=True)
    paths = [args.out / name for name in ['normalizado.csv', 'alteracoes.csv', 'relatorio.json']]
    if any(path.exists() or path.resolve() == args.source.resolve() for path in paths):
        raise ValueError('Saída já existe ou coincide com origem. Escolha outra pasta.')
    for path, data in zip(paths, [result['cleaned_csv'], result['changes_csv'], json.dumps(result, ensure_ascii=False, indent=2)]):
        with path.open('x', encoding='utf-8', newline='') as stream:
            stream.write(data)
    print(json.dumps(result['summary'], ensure_ascii=False))


if __name__ == '__main__':
    main()
