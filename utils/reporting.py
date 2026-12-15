"""Localized numeric tables used by the desktop UI, clipboard, and files."""

import csv
from io import StringIO

from core.calculator import display, ml, percent_of
from core.models import Reagent

NAMES = {
    "water": ("去离子水", "Deionized water"),
    "acr": ("丙烯酰胺 / 双丙烯酰胺", "Acrylamide / Bis"),
    "tris": ("Tris-HCl 缓冲液", "Tris-HCl buffer"),
    "sds": ("十二烷基硫酸钠", "Sodium dodecyl sulfate"),
    "aps": ("过硫酸铵", "Ammonium persulfate"),
    "temed": ("四甲基乙二胺", "TEMED"),
    "resolving": ("分离胶", "Resolving gel"),
    "stacking": ("浓缩胶", "Stacking gel"),
    "combined": ("试剂消耗汇总", "Combined reagent use"),
    "total": ("合计", "Total"),
}
SAFETY = (
    "未聚合丙烯酰胺具有神经毒性。按实验室规范使用 APS 和 TEMED，并参照试剂说明书确认聚合条件。",
    "Unpolymerized acrylamide is neurotoxic. Follow laboratory procedures for APS and TEMED and verify polymerization conditions against reagent documentation.",
)


def localized(pair, language):
    return pair[language == "en"]


def label(key, language):
    return localized(NAMES[key], language)


def stock_text(row, places=6):
    if row.stock is None:
        return "—"
    if row.ph is not None:
        return f"{display(row.stock, places)} M · pH {display(row.ph, places)}"
    if row.ratio is not None:
        return f"{display(row.stock, places)}% · {display(row.ratio, places)}:1"
    if row.key == "temed":
        return "100% v/v"
    return f"{display(row.stock, places)}% w/v"


def concentration(row, value, places):
    if value is None:
        return "—"
    unit = {"tris": " mM", "acr": "%T", "temed": "% v/v"}.get(row.key, "% w/v")
    return f"{display(value, places)}{unit}"


def headers(language, order="auto"):
    names = ("试剂 (中文)", "Reagent (Chinese)")
    columns = (("母液浓度", "Stock"), ("目标终浓度", "Target"),
               ("反算终浓度", "Calculated final"), ("% 体积", "Volume %"))
    translated = [localized(pair, language) for pair in columns]
    units = ("mL", "μL") if order == "mL" else ("μL", "mL")
    return (localized(names, language), "Reagent (English)", *translated[:3], *units, translated[-1])


def table_rows(rows, total, order="auto", *, places=6):
    for row in (*rows, Reagent("total", total)):
        zh, en = NAMES[row.key]
        ul_value = display(row.volume_ul, places)
        ml_value = display(ml(row.volume_ul), places + 3)
        volumes = (ml_value, ul_value) if order == "mL" else (ul_value, ml_value)
        yield (zh, en, stock_text(row, places),
               concentration(row, row.target, places), concentration(row, row.actual, places),
               *volumes, display(percent_of(row.volume_ul, total), places))


def sections(report):
    for recipe in report.recipes:
        yield recipe.gel, recipe.rows, recipe.total_ul, recipe
    if report.combined:
        yield "combined", report.combined, report.combined_ul, None


def checks(report, recipe, language, places=6):
    def fmt(value):
        return display(value, places)

    if recipe is None:
        return "合计体积校验通过" if language == "zh" else "Combined volume verified"
    crosslink = f"%C = {fmt(recipe.crosslink_percent)}%"
    if report.mode != "reverse":
        status = localized(("总体积及终浓度校验通过", "Total volume and final concentrations verified"), language)
        return f"{status}  ·  {crosslink}"
    nominal, actual = fmt(recipe.nominal_ul), fmt(recipe.total_ul)
    delta, delta_t = fmt(recipe.delta_ul), fmt(recipe.delta_t)
    if recipe.delta_ul > 0:
        delta = "+" + delta
    if recipe.delta_t > 0:
        delta_t = "+" + delta_t
    if language == "zh":
        heading = "体积不一致" if recipe.delta_ul else "体积一致"
        return f"{heading} · 标称 {nominal} μL／实际 {actual} μL（Δ {delta} μL） · Δ%T {delta_t} 个百分点 · {crosslink}"
    heading = "Volume mismatch" if recipe.delta_ul else "Volume matches"
    return f"{heading} · Nominal {nominal} μL / actual {actual} μL (Δ {delta} μL) · Δ%T {delta_t} pp · {crosslink}"


def csv_text(records, language, order="auto"):
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("Timestamp", "Mode", "Section", *headers(language, order), "Verification"))
    for timestamp, report in records:
        for key, rows, total, recipe in sections(report):
            summary = checks(report, recipe, language, 12)
            for row in table_rows(rows, total, order, places=12):
                writer.writerow((timestamp, report.mode, label(key, language), *row, summary))
    return output.getvalue()


def plain_text(report, language, order="auto"):
    lines = ["GelLab · SDS-PAGE"]
    for key, rows, total, recipe in sections(report):
        lines.extend(("", label(key, language), checks(report, recipe, language, 12),
                      "\t".join(headers(language, order))))
        lines.extend("\t".join(row) for row in table_rows(rows, total, order, places=12))
        if recipe:
            for code, value in recipe.warnings:
                lines.append(warning_text(code, value, language))
    lines.extend(("", localized(SAFETY, language)))
    return "\n".join(lines) + "\n"


def warning_text(code, value, language):
    if code == "small":
        reagent = label(value, language)
        return localized((f"{reagent}少于 1 μL，请核对移液器量程与精度。",
                          f"{reagent} is below 1 μL. Check your pipette range and precision."), language)
    return localized((f"凝胶浓度偏离常用参考范围（{value}）。",
                      f"Gel concentration is outside the typical reference range ({value})."), language)
