import unittest
from pathlib import Path
from classificatore_letterario_v050 import build
class TestCatalogo(unittest.TestCase):
    def test_inventory(self):
        data=build(Path(__file__).resolve().parents[1])
        self.assertEqual(len(data["opere"]),520)
        self.assertEqual(data["approfondimenti"],505)
        enriched=[o for o in data["opere"] if "approfondimento_storico" in o]
        self.assertEqual(len(enriched),505)
        self.assertTrue(all(o["approfondimento_storico"]["fonti"] or o["approfondimento_storico"]["stato"] == "ricerca_da_completare" for o in enriched))
        self.assertEqual(data["conteggi"],{"contesto_preliminare_esistente":94,"da_verificare":426})
        self.assertTrue(all(o["data_composizione"] is None and o["luogo_composizione"] is None for o in data["opere"]))
if __name__=="__main__":
    unittest.main()
