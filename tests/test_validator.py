import unittest

from core.calculator import calculate
from core.models import InputError
from core.presets import default_payload


class ValidatorTests(unittest.TestCase):
    def reject(self, key, value, reason, *, stock=False):
        payload = default_payload()
        container = payload["layers"]["resolving"]
        if stock:
            container = container["stocks"]
        elif key in payload:
            container = payload
        container[key] = value
        with self.assertRaises(InputError) as ctx:
            calculate(payload)
        self.assertEqual((ctx.exception.field, ctx.exception.reason), (key, reason))

    def test_zero_stocks(self):
        for key in ("acr_stock", "tris_stock", "sds_stock", "aps_stock"):
            with self.subTest(key=key):
                self.reject(key, "0", "positive", stock=True)

    def test_negative_and_fractional(self):
        self.reject("volume", "-1", "positive")
        self.reject("extra", "-1", "nonnegative")
        self.reject("count", "0.5", "integer")
        self.reject("count", "0", "positive")
        self.reject("temed", "101", "percent_range", stock=True)
        self.reject("ph", "15", "ph_range", stock=True)

    def test_non_numeric_and_nonfinite(self):
        for raw, reason in (("abc", "numeric"), ("2 mL", "numeric"), ("1_000", "numeric"),
                            ("NaN", "finite"), ("Infinity", "finite"), ("-Inf", "finite")):
            with self.subTest(raw=raw):
                self.reject("volume", raw, reason)

    def test_above_stock(self):
        self.reject("target", "30.1", "above_stock")
        self.reject("tris_target", "1501", "above_stock", stock=True)
        self.reject("sds_target", "11", "above_stock", stock=True)
        self.reject("aps_target", "11", "above_stock", stock=True)

    def test_negative_water(self):
        payload = default_payload()
        payload["layers"]["resolving"]["stocks"]["temed"] = "100"
        with self.assertRaisesRegex(InputError, "negative_water"):
            calculate(payload)

    def test_invalid_reverse_volumes(self):
        payload = default_payload("reverse")
        payload["volumes"]["water"] = "-1"
        with self.assertRaisesRegex(InputError, "water: nonnegative"):
            calculate(payload)
        payload["volumes"] = dict.fromkeys(payload["volumes"], "0")
        with self.assertRaisesRegex(InputError, "volume: positive"):
            calculate(payload)

    def test_ratio_and_magnitude(self):
        self.reject("ratio", "29:0", "positive", stock=True)
        self.reject("volume", "1e1000", "magnitude")
        self.reject("volume", "0.1234567890123456789012345678912345", "precision")


if __name__ == "__main__":
    unittest.main()
