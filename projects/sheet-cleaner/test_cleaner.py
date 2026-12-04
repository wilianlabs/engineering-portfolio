import csv
import io
import unittest
from pathlib import Path
from cleaner import preview, normalize_amount, normalize_date


class CleanerTests(unittest.TestCase):
    def test_sample_preservation_duplicates_conflicts_and_review(self):
        source = Path(__file__).with_name('sample.csv').read_text(encoding='utf-8')
        result = preview(source)
        self.assertEqual([r['estado'] for r in result['rows']], ['OK', 'DUPLICADO', 'CONFLITO', 'REVISAO', 'INVALIDO', 'OK'])
        self.assertEqual(result['rows'][0]['valor'], '1234.56')
        self.assertEqual(result['rows'][3]['data'], '03/04/2026')
        self.assertEqual(Path(__file__).with_name('sample.csv').read_text(encoding='utf-8'), source)
        rows = list(csv.DictReader(io.StringIO(result['cleaned_csv'])))
        self.assertTrue(rows[-1]['nome'].startswith("'="))
        self.assertTrue(rows[-1]['valor'].startswith("'-"))
        self.assertTrue(any(r['regra'] == 'prefixo_seguro_na_exportacao' for r in result['changes']))

    def test_explicit_date_decimal_policies_and_tsv(self):
        self.assertEqual(normalize_date('03/04/2026', 'dmy'), '2026-04-03')
        with self.assertRaises(ValueError): normalize_date('31/02/2026', 'dmy')
        for value in ['NaN', '1,234', '1.00', 'Infinity']:
            with self.assertRaises(ValueError): normalize_amount(value, 'br')
        self.assertEqual(normalize_amount('1.20', 'dot'), '1.20')
        self.assertEqual(preview('id\tnome\tdata\tvalor\nx\tX Exemplo\t2026-01-01\t1.20', '\t', 'review', 'dot')['rows'][0]['estado'], 'OK')

    def test_reject_bad_shapes_and_preserve_empty(self):
        for source in ['', 'id,nome,data,valor,id', 'id,nome,data,valor\nx,y,z,1,extra']:
            with self.assertRaises(ValueError): preview(source)
        self.assertEqual(preview('id,nome,data,valor\n')['rows'], [])
        report = preview('id,nome,data,valor,=COLUNA\nx,X Exemplo,2026-01-01,1,teste')
        self.assertIn("'=coluna", report['cleaned_csv'].splitlines()[0])


if __name__ == '__main__': unittest.main()
