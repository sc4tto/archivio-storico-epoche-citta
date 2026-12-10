import tempfile
import unittest
from pathlib import Path

from genera_indice_letterario_v090 import catalogue, generate
from classificatore_letterario_v050 import ROOT


class TestIndiceLetterario(unittest.TestCase):
    def test_catalogue_has_every_work_and_no_invented_dates(self):
        rows = catalogue(ROOT)
        self.assertEqual(len(rows), 520)
        self.assertEqual(len({row["id"] for row in rows}), 520)
        self.assertTrue(all(row["pagina"].startswith("opere/LET-") for row in rows))
        self.assertTrue(all(isinstance(row["fonti"], list) for row in rows))

    def test_generated_index_contains_filters_and_all_records(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "indice-opere.html"
            summary = generate(ROOT, output)
            markup = output.read_text(encoding="utf-8")
            self.assertEqual(summary["opere"], 520)
            self.assertIn('name="q"', markup)
            self.assertIn('name="tradizione"', markup)
            self.assertIn('name="epoca"', markup)
            self.assertIn('name="territorio"', markup)
            self.assertIn('name="stato"', markup)
            self.assertIn('const [home,research,geography]', markup)
            self.assertIn('mapLimit(base,12', markup)


if __name__ == "__main__":
    unittest.main()
