"""SDS-PAGE calculations. Internal volumes are in microliters."""

from dataclasses import replace
from decimal import Decimal as D, Context, localcontext
from fractions import Fraction

from .models import GELS, REAGENTS, InputError, Reagent, Recipe, Report
from .validator import not_above, number, stocks_from

CALC_CONTEXT = Context(prec=80)
SMALL_UL = D("1")


def display(value, places=6):
    """Readable rounding with scientific notation for small nonzero values."""
    if value is None:
        return "—"
    if not value:
        return "0"
    if abs(value) < D(10) ** -places or abs(value) >= D("1e12"):
        coefficient, exponent = f"{value:.{min(places, 10)}E}".split("E")
        if "." in coefficient:
            coefficient = coefficient.rstrip("0").rstrip(".")
        return f"{coefficient}E{int(exponent):+d}"
    formatted = f"{value:.{places}f}"
    return formatted.rstrip("0").rstrip(".") if "." in formatted else formatted


def percent_of(volume, total):
    with localcontext(CALC_CONTEXT):
        return 100 * volume / total


def ml(volume):
    with localcontext(CALC_CONTEXT):
        return volume / 1000


def close(actual, expected):
    if actual == expected:
        return True
    return abs(actual - expected) <= max(abs(actual), abs(expected)) * D("1e-35")


def reagent_rows(stocks, target):
    return (
        Reagent("water", D(0)),
        Reagent("acr", D(0), stocks.acr_stock, target, ratio=stocks.ratio),
        Reagent("tris", D(0), stocks.tris_stock, stocks.tris_target, ph=stocks.ph),
        Reagent("sds", D(0), stocks.sds_stock, stocks.sds_target),
        Reagent("aps", D(0), stocks.aps_stock, stocks.aps_target),
        Reagent("temed", D(0), D(100), stocks.temed),
    )


def stock_in_target_units(row):
    return row.stock * 1000 if row.key == "tris" else row.stock


def warnings_for(gel, rows):
    target = rows[1].actual
    low, high = (D(6), D(20)) if gel == "resolving" else (D(3), D(6))
    warnings = []
    if not low <= target <= high:
        warnings.append(("uncommon", f"{low}–{high}%T"))
    warnings.extend(
        ("small", row.key) for row in rows if 0 < row.volume_ul < SMALL_UL
    )
    return tuple(warnings)


def finish(gel, total, nominal, rows, stocks, formulas):
    rows = tuple(
        replace(row, actual=row.volume_ul * stock_in_target_units(row) / total)
        if row.stock is not None else row
        for row in rows
    )
    if not close(sum(row.volume_ul for row in rows), total):
        raise InputError("volume", "check")
    crosslink = 100 / (stocks.ratio + 1)
    formulas.append(("ratio", f"%C = 100 ÷ ({display(stocks.ratio)} + 1) = {display(crosslink)}%"))
    return Recipe(gel, total, crosslink, rows, nominal, tuple(formulas), warnings_for(gel, rows))


def forward(gel, layer, count, extra):
    target = number(layer["target"], "target", positive=True)
    volume = number(layer["volume"], "volume", positive=True)
    stocks = stocks_from(layer["stocks"])
    not_above(target, stocks.acr_stock, "target")
    total = volume * 1000 * count * (1 + extra / 100)
    formulas = [("volume", f"V = {display(volume)} mL × {display(count, 0)} × "
                 f"(1 + {display(extra)}/100) = {display(total)} μL")]
    water, *solute_rows = reagent_rows(stocks, target)
    rows = []
    for row in solute_rows:
        stock = stock_in_target_units(row)
        volume_ul = total * row.target / stock
        rows.append(replace(row, volume_ul=volume_ul))
        unit = "mM" if row.key == "tris" else "%"
        formulas.append((row.key, f"V = {display(total)} μL × {display(row.target)} {unit} ÷ "
                         f"{display(stock)} {unit} = {display(volume_ul)} μL"))
    water_fraction = 1 - sum(
        Fraction(row.target) / Fraction(stock_in_target_units(row)) for row in rows
    )
    if water_fraction < 0:
        raise InputError("water", "negative_water")
    remainder = total * D(water_fraction.numerator) / D(water_fraction.denominator)
    terms = " + ".join(display(row.volume_ul) for row in rows)
    formulas.append(("water", f"V = {display(total)} − ({terms}) = {display(remainder)} μL"))
    recipe = finish(gel, total, total, [replace(water, volume_ul=remainder), *rows], stocks, formulas)
    if any(not close(row.actual, row.target) for row in recipe.rows if row.stock is not None):
        raise InputError("target", "check")
    return recipe


def reverse(gel, layer, raw_volumes, unit):
    target = number(layer["target"], "target")
    nominal = 1000 * number(layer["volume"], "volume", positive=True)
    stocks = stocks_from(layer["stocks"], reverse=True)
    if unit not in ("μL", "mL"):
        raise InputError("volume", "unit")
    factor = 1000 if unit == "mL" else 1
    volumes = {key: factor * number(raw_volumes[key], key) for key in REAGENTS}
    total = sum(volumes.values())
    if not total:
        raise InputError("volume", "positive")
    terms = " + ".join(display(volumes[key]) for key in REAGENTS)
    formulas = [("volume", f"V = {terms} = {display(total)} μL")]
    rows = []
    for row in reagent_rows(stocks, target):
        volume = volumes[row.key]
        rows.append(replace(row, volume_ul=volume, target=target if row.key == "acr" else None))
        if row.stock is None:
            formulas.append((row.key, f"V = {display(volume)} μL"))
            continue
        stock = stock_in_target_units(row)
        concentration_unit = "mM" if row.key == "tris" else "%"
        formulas.append((row.key, f"C = {display(stock)} {concentration_unit} × {display(volume)} μL "
                         f"÷ {display(total)} μL = {display(stock * volume / total)} {concentration_unit}"))
    return finish(gel, total, nominal, rows, stocks, formulas)


def calculate(payload):
    with localcontext(CALC_CONTEXT):
        mode, gel = payload["mode"], payload["gel"]
        if mode not in ("quick", "dual", "reverse") or gel not in GELS:
            raise ValueError("Unknown calculation mode or gel type")
        layers = payload["layers"]
        if mode == "reverse":
            recipe = reverse(gel, layers[gel], payload["volumes"], payload["input_unit"])
            return Report(mode, (recipe,))
        count = number(payload["count"], "count", positive=True)
        if count != count.to_integral_value():
            raise InputError("count", "integer")
        extra = number(payload["extra"], "extra")
        selected = GELS if mode == "dual" else (gel,)
        recipes = []
        for key in selected:
            try:
                recipes.append(forward(key, layers[key], count, extra))
            except InputError as exc:
                exc.gel = key
                raise
        recipes = tuple(recipes)
        if mode != "dual":
            return Report(mode, recipes)

        combined = {}
        for recipe in recipes:
            for row in recipe.rows:
                previous = combined.get(row.identity)
                combined[row.identity] = replace(
                    row, volume_ul=row.volume_ul + (previous.volume_ul if previous else 0),
                    target=None, actual=None,
                )
        rows = tuple(sorted(combined.values(), key=lambda row: REAGENTS.index(row.key)))
        total = sum(recipe.total_ul for recipe in recipes)
        if not close(sum(row.volume_ul for row in rows), total):
            raise InputError("volume", "check")
        return Report(mode, recipes, rows, total)
