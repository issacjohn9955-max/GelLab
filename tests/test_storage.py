import csv
import io
import tempfile
import unittest
from pathlib import Path

from core.calculator import calculate
from core.presets import default_payload
from utils.reporting import csv_text, plain_text
from utils.storage import Store, StorageError


class StorageAndExportTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.file = Path(self.directory.name) / "nested" / "gellab.json"
        self.store = Store(self.file)

    def test_preset_history_and_reload(self):
        payload = default_payload()
        state = self.store.save_preset("常用 10%", payload)
        key = next(iter(state["presets"]))
        self.store.rename(key, "对照")
        other = Store(self.file)
        self.assertEqual(other.read()["presets"][key]["name"], "对照")
        self.assertEqual(other.read()["presets"][key]["payload"], payload)
        other.record(payload, {"resolving": payload["layers"]["resolving"]["stocks"]})
        self.store.delete(key)
        latest = other.read()
        self.assertEqual(latest["presets"], {})
        self.assertEqual(latest["history"][0]["payload"], payload)
        self.assertTrue(latest["history"][0]["time"][:10])
        self.assertEqual(latest["settings"]["resolving"]["acr_stock"], "30")

    def test_corrupt_data_is_preserved(self):
        self.file.parent.mkdir()
        self.file.write_text("{broken", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.save_preset("name", default_payload())
        self.assertEqual(self.file.read_text(encoding="utf-8"), "{broken")

    def test_csv_and_text_have_dual_language_names_and_both_units(self):
        report = calculate(default_payload())
        rows = list(csv.reader(io.StringIO(csv_text([("2026-12-15", report)], "zh", "mL"))))
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[0][8:10], ["mL", "μL"])
        self.assertEqual(rows[1][3:5], ["去离子水", "Deionized water"])
        self.assertEqual(rows[-2][8:10], ["0.0045", "4.5"])
        text = plain_text(report, "en")
        self.assertIn("Resolving gel", text)
        self.assertIn("0.075% v/v", text)


if __name__ == "__main__":
    unittest.main()
