import tempfile
import unittest
from pathlib import Path
from demo import generate, message, xml
from importer import open_db, process_email, export_report, parse_invoice, safe_cell


class ImportTests(unittest.TestCase):
    def test_repeat_conflict_invalid_and_original_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            generate(root/'inbox')
            before = {p.name: p.read_bytes() for p in (root/'inbox').glob('*')}
            db = open_db(root/'notes.sqlite')
            for path in sorted((root/'inbox').glob('*')):
                process_email(db, path)
            self.assertEqual([r[0] for r in db.execute('SELECT status FROM events')],
                             ['IMPORTADO','DUPLICADO','CONFLITO','FALHA','IGNORADO'])
            self.assertEqual(db.execute('SELECT cents FROM invoices').fetchone()[0], 12345)
            process_email(db, root/'inbox/01-valida.eml')
            self.assertEqual(db.execute('SELECT count(*) FROM invoices').fetchone()[0], 1)
            result = export_report(db, root/'report')
            self.assertEqual(result['events']['DUPLICADO'], 2)
            self.assertEqual(before, {p.name: p.read_bytes() for p in (root/'inbox').glob('*')})
            db.close()
            db = open_db(root/'notes.sqlite')
            self.assertEqual(db.execute('SELECT count(*) FROM invoices').fetchone()[0], 1)
            db.close()

    def test_xml_security_test_environment_and_amounts(self):
        for raw in [b'<!DOCTYPE x [<!ENTITY a "boom">]><x>&a;</x>', xml().replace(b'<tpAmb>2',b'<tpAmb>1'),
                    xml(total='-1.00'), xml(total='1.001'), xml().replace(b'2026-01-10', b'2026-02-30'), b'x'*256001]:
            with self.subTest(raw=raw[:60]), self.assertRaises(Exception):
                parse_invoice(raw)
        self.assertEqual(parse_invoice(xml(total='0.00'))['cents'], 0)

    def test_attachment_path_and_formula_stay_inert(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sample = root/'mail.eml'
            sample.write_bytes(message(xml().replace(b'Fornecedor Fict', b'=1+1 Fornecedor Fict'), '../../escape.xml'))
            db = open_db(root/'db.sqlite')
            process_email(db, sample)
            export_report(db, root/'report')
            self.assertIn("'=1+1", (root/'report/notas.csv').read_text(encoding='utf-8-sig'))
            self.assertFalse((root/'escape.xml').exists())
            db.close()
        self.assertEqual(safe_cell('@SUM(1)'), "'@SUM(1)")


if __name__ == '__main__':
    unittest.main()
