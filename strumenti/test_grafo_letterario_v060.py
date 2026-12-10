import unittest
from pathlib import Path
from grafo_letterario_v060 import graph
ROOT=Path(__file__).resolve().parents[1]
class TestGrafo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g=graph(ROOT)
    def test_inventory(self):
        c=self.g["conteggi"]
        self.assertEqual(c["nodi"]["opera"],520)
        self.assertEqual(c["nodi"]["record_ricerca"],426)
        self.assertEqual(c["relazioni"]["contesto_culturale"],94)
        self.assertEqual(c["relazioni"]["appartiene_al_repertorio"],520)
        self.assertEqual(sum(n["tipo"]=="record_ricerca" and n["stato"]=="ricerca_da_completare" for n in self.g["nodi"]),116)
    def test_integrity(self):
        nodes={n["id"] for n in self.g["nodi"]}
        self.assertEqual(len(nodes),len(self.g["nodi"]))
        self.assertEqual(len({e["id"] for e in self.g["relazioni"]}),len(self.g["relazioni"]))
        for e in self.g["relazioni"]:
            self.assertIn(e["da"],nodes)
            self.assertIn(e["a"],nodes)
            self.assertTrue(e["provenienza"])
            if e["tipo"] in ("finestra_ricerca","macroregione_candidata"):
                self.assertEqual(e["stato"],"candidato")
            self.assertNotIn(e["tipo"],("luogo_composizione","luogo_rappresentazione","luogo_ambientazione"))
        self.assertEqual(self.g,graph(ROOT))
if __name__=="__main__":
    unittest.main()
