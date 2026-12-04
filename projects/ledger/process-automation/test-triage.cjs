const {test} = require('node:test');
const assert = require('node:assert/strict');
const {triageRows, safeSheetText} = require('./triage.js');

test('preserves cents and keeps valid transactions pending human review', () => {
  const result = triageRows([['DEMO-1', '2026-12-01', '1000.00'], ['DEMO-2', '2026-12-02', '-25.30']]);
  assert.deepEqual(result.map(r => r.cents), [100000, -2530]);
  assert.ok(result.every(r => r.status === 'PENDENTE_REVISAO'));
});
test('distinguishes repeated content from conflicting identifiers', () => {
  const rows = [['DEMO-1', '2026-12-01', '10.00'], ['DEMO-1', '2026-12-01', '10.00'], ['DEMO-1', '2026-12-01', '20.00']];
  assert.deepEqual(triageRows(rows).map(r => r.status), ['PENDENTE_REVISAO', 'DUPLICADO', 'CONFLITO']);
});
test('rejects malformed amounts, invalid dates and unsafe identifiers', () => {
  const rows = [['A', '2026-02-30', '1.00'], ['B', '2026-12-01', '1.001'], ['C', '2026-12-01', 'NaN'], ['=IMPORTXML()', '2026-12-01', '1.00'], ['D', '2026-12-01', '0.00']];
  rows.push(['E', '2026-99-99', '1.00']);
  assert.ok(triageRows(rows).every(r => r.status === 'INVALIDO'));
  assert.equal(safeSheetText('=IMPORTXML()'), "'=IMPORTXML()");
});
test('re-running the same batch is deterministic and never mutates input', () => {
  const rows = Object.freeze([Object.freeze(['DEMO-1', '2026-12-01', '1.00'])]);
  assert.deepEqual(triageRows(rows), triageRows(rows));
});
