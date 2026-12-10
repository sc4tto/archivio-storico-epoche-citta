import json
import tempfile
import unittest
from pathlib import Path
from indicizza_materiali_v080 import scan
OID="LET-0123456789abcd"
class TestMateriali(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=root/"_DA_CLASSIFICARE"/"tradizione"/(OID+"_titolo")
            folder.mkdir(parents=True)
            (folder/"scheda.json").write_text(json.dumps({"id":OID}),encoding="utf-8")
            for category in ("foto","pdf"):
                d=folder/category
                d.mkdir()
                (d/"file.pdf").write_bytes(b"identical")
                (d/"README.md").write_text("placeholder",encoding="utf-8")
            r=scan(root,{OID})
            self.assertEqual(r["conteggi"],{"opere_trovate":1,"opere_con_materiali":1,"file":2,"impronte_distinte":1,"copie_ripetute":1,"pubblicabili":0})
            self.assertTrue(all(x["pubblicazione"]=="privato" for x in r["materiali"]))
            self.assertEqual(r,scan(root,{OID}))
            self.assertTrue(all(not Path(x["percorso_relativo"]).is_absolute() for x in r["materiali"]))
    def test_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"scheda.json").write_text('{"id":"unknown"}',encoding="utf-8")
            r=scan(root,{OID})
            self.assertEqual(r["materiali"],[])
            self.assertEqual(len(r["problemi"]),1)
            self.assertEqual(r["opere_non_trovate"],[OID])
if __name__=="__main__":
    unittest.main()
