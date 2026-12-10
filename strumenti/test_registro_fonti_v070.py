import unittest
from pathlib import Path
from registro_fonti_v070 import registry
from classificatore_letterario_v050 import load
from grafo_letterario_v060 import graph
ROOT=Path(__file__).resolve().parents[1]
class TestFonti(unittest.TestCase):
    def test_inventory(self):
        r=registry(ROOT)
        self.assertEqual(r["conteggi"],{"fonti":101,"riferimenti":377,"opere_con_riferimenti":310,"lacune":{"contesto_geografico_senza_ricerca_individuale":94,"senza_riferimenti":116}})
        sources={s["id"]:s for s in r["fonti"]}
        original=load(ROOT/"strumenti/approfondimenti_letterari_v051.json")["opere"]
        for l in r["collegamenti"]:
            self.assertEqual(l["metadati_originali"],original[l["opera"]]["fonti"][l["indice"]])
            self.assertEqual(sources[l["fonte"]]["url"],l["metadati_originali"]["url"])
            self.assertIn(l["opera"],sources[l["fonte"]]["opere"])
        self.assertEqual(set(sources),{n["id"] for n in graph(ROOT)["nodi"] if n["tipo"]=="fonte"})
        self.assertTrue(all(s["verifica_contenuto"]=="non_eseguita" for s in r["fonti"]))
        self.assertEqual(r,registry(ROOT))
if __name__=="__main__":
    unittest.main()
