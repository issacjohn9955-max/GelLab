"""Built-in templates, using the units documented in models.Stocks."""

from .models import GELS, STOCK_FIELDS

_COMMON = ("30", "29", "10", "0.1", "10", "0.1")
_LAYER = {
    "resolving": ("1.5", "375", "8.8", "0.075", "10", "6"),
    "stacking": ("1.0", "125", "6.8", "0.1", "5", "2"),
}


def default_stocks(gel):
    acr, ratio, sds, sds_final, aps, aps_final = _COMMON
    tris, tris_final, ph, temed, _, _ = _LAYER[gel]
    return dict(zip(STOCK_FIELDS, (
        acr, ratio, tris, tris_final, ph, sds, sds_final, aps, aps_final, temed,
    )))


def default_payload(mode="quick", gel="resolving"):
    layers = GELS if mode == "dual" else (gel,)
    payload = {
        "mode": mode, "gel": gel, "count": "1", "extra": "0",
        "layers": {key: {
            "target": _LAYER[key][4], "volume": _LAYER[key][5],
            "stocks": default_stocks(key),
        } for key in layers},
    }
    if mode == "reverse":
        payload["input_unit"] = "μL"
        payload["volumes"] = dict(zip(
            ("water", "acr", "tris", "sds", "aps", "temed"),
            ("1800", "1458", "1125", "45", "45", "3"),
        ))
        payload["layers"][gel]["volume"] = "4"
    return payload


def builtins():
    for gel, concentrations in (("stacking", ("5",)), ("resolving", ("8", "10", "12", "15"))):
        for concentration in concentrations:
            payload = default_payload(gel=gel)
            payload["layers"][gel]["target"] = concentration
            yield f"{gel}-{concentration}", concentration, gel, payload
