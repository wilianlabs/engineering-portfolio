/* Spreadsheet preparation demo. No accounting entries, network or real data. */
function triageRows(rows) {
  const seen = new Map();
  return rows.map((row, index) => {
    const [rawId, rawDate, rawAmount] = row;
    const id = String(rawId ?? '').trim();
    const date = String(rawDate ?? '').trim();
    const amount = String(rawAmount ?? '').trim();
    const parsed = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date);
    const timestamp = Date.parse(date + 'T00:00:00Z');
    const validDate = parsed && Number.isFinite(timestamp) && new Date(timestamp).toISOString().slice(0, 10) === date;
    let cents = null;
    if (/^-?\d{1,10}\.\d{2}$/.test(amount)) {
      const negative = amount.startsWith('-');
      const [whole, fraction] = amount.replace('-', '').split('.');
      cents = (Number(whole) * 100 + Number(fraction)) * (negative ? -1 : 1);
    }
    let status = 'PENDENTE_REVISAO';
    let reason = 'Validar origem e categoria antes de contabilizar.';
    if (!/^[A-Z0-9-]{1,40}$/.test(id) || !validDate || cents === null || cents === 0) {
      status = 'INVALIDO'; reason = 'Confira identificador, data ISO e valor não zero com duas casas.';
    } else {
      const signature = date + ':' + cents;
      if (seen.has(id)) {
        const same = seen.get(id) === signature;
        status = same ? 'DUPLICADO' : 'CONFLITO';
        reason = same ? 'Mesmo identificador e conteúdo no lote.' : 'Mesmo identificador com conteúdo diferente; investigar.';
      } else seen.set(id, signature);
    }
    return {line: index + 2, id, date, cents, status, reason};
  });
}

/* Google Apps Script adapter: use only a dedicated synthetic demonstration sheet.
   Core rules tested locally; this adapter requires validation inside Google Sheets. */
function prepareDemoReview() {
  const book = SpreadsheetApp.getActiveSpreadsheet();
  if (book.getName() !== 'DEMO-SINTETICA-TRIAGEM') throw new Error('Use a planilha de demonstração indicada.');
  const inbox = book.getSheetByName('Entrada');
  if (!inbox || inbox.getLastRow() < 2) throw new Error('Inclua cabeçalho e dados fictícios na aba Entrada.');
  const lock = LockService.getDocumentLock();
  lock.waitLock(10000);
  try {
    const values = inbox.getDataRange().getDisplayValues();
    if (values[0].slice(0, 3).join('|') !== 'id|date|amount') throw new Error('Cabeçalho esperado: id, date, amount.');
    const result = triageRows(values.slice(1).filter(row => row.some(value => value !== '')));
    const output = [['linha', 'id', 'data', 'centavos', 'estado', 'motivo'],
      ...result.map(r => [r.line, safeSheetText(r.id), safeSheetText(r.date), r.cents ?? '', r.status, r.reason])];
    // Create a distinct report; never overwrite a review or modify source data.
    const report = book.insertSheet('Revisao-' + Utilities.getUuid().slice(0, 8));
    report.getRange(1, 1, output.length, 6).setNumberFormat('@').setValues(output);
    report.setFrozenRows(1);
    return {rows: result.length, sheet: report.getName()};
  } finally { lock.releaseLock(); }
}

function safeSheetText(value) { return /^[=+@-]/.test(value) ? "'" + value : value; }
if (typeof module !== 'undefined') module.exports = {triageRows, safeSheetText};
