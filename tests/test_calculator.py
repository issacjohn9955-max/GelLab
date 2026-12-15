import unittest
from copy import deepcopy
from decimal import Decimal as D

from core.calculator import calculate, display
from core.presets import default_payload


class CalculatorTests(unittest.TestCase):
    def test_default_resolving_6_ml(self):
        recipe = calculate(default_payload()).recipes[0]
        self.assertEqual(recipe.total_ul, D(6000))
        self.assertEqual([row.volume_ul for row in recipe.rows],
                         list(map(D, ("2375.5", "2000", "1500", "60", "60", "4.5"))))
        self.assertEqual([row.actual for row in recipe.rows[1:]],
                         list(map(D, ("10", "375", "0.1", "0.1", "0.075"))))

    def test_default_stacking_2_ml(self):
        recipe = calculate(default_payload(gel="stacking")).recipes[0]
        self.assertEqual(recipe.total_ul, D(2000))
        self.assertEqual([display(row.volume_ul) for row in recipe.rows],
                         ["1374.666667", "333.333333", "250", "20", "20", "2"])

    def test_batch_overage(self):
        payload = default_payload()
        payload.update(count="3", extra="10")
        self.assertEqual(calculate(payload).recipes[0].total_ul, D(19800))

    def test_reverse_handout(self):
        payload = default_payload("reverse")
        original = deepcopy(payload)
        recipe = calculate(payload).recipes[0]
        self.assertEqual(payload, original)
        self.assertEqual([row.volume_ul for row in recipe.rows],
                         list(map(D, ("1800", "1458", "1125", "45", "45", "3"))))
        self.assertEqual(recipe.total_ul, D(4476))
        self.assertEqual(recipe.delta_ul, D(476))
        self.assertEqual(display(recipe.actual_t), "9.772118")
        self.assertEqual(display(recipe.delta_t), "-0.227882")
        self.assertEqual(display(recipe.rows[2].actual), "377.010724")

    def test_reverse_milliliters(self):
        payload = default_payload("reverse")
        expected = calculate(payload)
        payload["input_unit"] = "mL"
        payload["volumes"] = {key: str(D(value) / 1000) for key, value in payload["volumes"].items()}
        self.assertEqual(calculate(payload), expected)

    def test_dual_groups_tris_by_ph_and_stock_strength(self):
        payload = default_payload("dual")
        payload["count"] = "2"
        payload["extra"] = "5"
        payload["layers"]["stacking"]["stocks"]["tris_stock"] = "1.5"
        report = calculate(payload)
        self.assertEqual(report.combined_ul, D(16800))
        tris = [row for row in report.combined if row.key == "tris"]
        self.assertEqual({row.ph for row in tris}, {D("6.8"), D("8.8")})
        payload["layers"]["stacking"]["stocks"].update(ph="8.8", tris_stock="1")
        tris = [row for row in calculate(payload).combined if row.key == "tris"]
        self.assertEqual({row.stock for row in tris}, {D(1), D("1.5")})
        payload["layers"]["stacking"]["stocks"]["tris_stock"] = "1.5"
        self.assertEqual(len([row for row in calculate(payload).combined if row.key == "tris"]), 1)

    def test_dual_does_not_merge_different_acrylamide_mixes(self):
        payload = default_payload("dual")
        payload["layers"]["stacking"]["stocks"]["ratio"] = "37.5:1"
        acr = [row for row in calculate(payload).combined if row.key == "acr"]
        self.assertEqual({row.ratio for row in acr}, {D("29"), D("37.5")})

    def test_crosslink_ratio_independent_of_volume_and_percent_t(self):
        payload = default_payload()
        baseline = calculate(payload).recipes[0]
        payload["layers"]["resolving"].update(volume="3", target="15")
        changed = calculate(payload).recipes[0]
        self.assertEqual(changed.crosslink_percent, baseline.crosslink_percent)
        self.assertEqual(display(changed.crosslink_percent), "3.333333")

    def test_exact_zero_water_with_repeating_solute_fractions(self):
        payload = default_payload()
        layer = payload["layers"]["resolving"]
        layer.update(target="10")
        layer["stocks"].update(tris_stock="1.5", tris_target="500",
                               sds_stock="3", sds_target="1", aps_target="0", temed="0")
        self.assertEqual(calculate(payload).recipes[0].rows[0].volume_ul, D(0))

    def test_outside_range_and_sub_microliter_are_warnings(self):
        payload = default_payload()
        payload["layers"]["resolving"].update(target="4", volume="0.1")
        warnings = calculate(payload).recipes[0].warnings
        self.assertIn(("uncommon", "6–20%T"), warnings)
        self.assertIn(("small", "temed"), warnings)

    def test_display_preserves_a_small_nonzero_value(self):
        self.assertEqual(display(D("4.5")), "4.5")
        self.assertEqual(display(D("1.3e-8")), "1.3E-8")


if __name__ == "__main__":
    unittest.main()
