import tempfile
import unittest
from pathlib import Path
import json
from genera_centro_da_json_v3 import patrimonio_letterario

class TestPatrimonio(unittest.TestCase):
    def test_json_and_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / 'centro'
            data = out / 'dati'
            data.mkdir(parents=True)
            works = root / 'letteratura' / 'opere'
            works.mkdir(parents=True)
            oid = 'LET-1234567890abcd'
            (works / (oid + '.html')).write_text('test', encoding='utf-8')
            self.assertEqual(patrimonio_letterario(data,out,root), '')
            legacy = '<!-- ATLANTE-LETTERATURA-P3-TEST-START -->x<!-- ATLANTE-LETTERATURA-P3-TEST-END -->'
            (out / 'index.html').write_text(legacy, encoding='utf-8')
            self.assertEqual(patrimonio_letterario(data,out,root),legacy)
            payload = dict(marker='P3-TEST',titolo='Test',nota='Preliminare',opere=[dict(id=oid,titolo='<Opera>',autore='Autore')])
            p = data / '07_patrimonio_letterario.json'
            p.write_text(json.dumps(payload),encoding='utf-8')
            result = patrimonio_letterario(data,out,root)
            self.assertIn('&lt;Opera&gt;',result)
            self.assertIn('../letteratura/opere/'+oid+'.html',result)
            self.assertEqual(result,patrimonio_letterario(data,out,root))
            payload['opere'].append(payload['opere'][0])
            p.write_text(json.dumps(payload),encoding='utf-8')
            with self.assertRaises(ValueError):
                patrimonio_letterario(data,out,root)

if __name__ == '__main__':
    unittest.main()
