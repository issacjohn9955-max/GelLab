"""Validate user-entered numbers before they enter a calculation."""

import re
from decimal import Decimal as D, InvalidOperation, localcontext

from .models import InputError, STOCK_FIELDS, Stocks

NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")


def number(raw, field, *, positive=False):
    value = str(raw).strip()
    if len(value) > 80:
        raise InputError(field, "precision")
    try:
        parsed = D(value)
    except InvalidOperation:
        raise InputError(field, "numeric") from None
    if not parsed.is_finite():
        raise InputError(field, "finite")
    if not NUMBER.fullmatch(value):
        raise InputError(field, "numeric")
    # Keep arithmetic and display practical across platforms and reject pathological exponents.
    if parsed and not (-24 <= parsed.adjusted() <= 24):
        raise InputError(field, "magnitude")
    if len(parsed.as_tuple().digits) > 28:
        raise InputError(field, "precision")
    if parsed < 0 or (positive and parsed == 0):
        raise InputError(field, "positive" if positive else "nonnegative")
    return parsed if parsed else D(0)


def not_above(value, limit, field, reason="above_stock"):
    if value > limit:
        raise InputError(field, reason)


def mass_ratio(raw):
    ratio = str(raw).strip()
    if ":" not in ratio:
        return number(ratio, "ratio", positive=True)
    left, _, right = ratio.partition(":")
    acr = number(left, "ratio", positive=True)
    bis = number(right, "ratio", positive=True)
    with localcontext() as context:
        context.prec = 80
        return acr / bis


def stocks_from(raw, *, reverse=False):
    values = {}
    for key in STOCK_FIELDS:
        if reverse and key in ("tris_target", "sds_target", "aps_target", "temed"):
            values[key] = D(0)
        elif key == "ratio":
            values[key] = mass_ratio(raw[key])
        else:
            values[key] = number(raw[key], key, positive=key.endswith("_stock"))
    not_above(values["ph"], D(14), "ph", "ph_range")
    not_above(values["temed"], D(100), "temed", "percent_range")
    not_above(values["tris_target"], values["tris_stock"] * 1000, "tris_target")
    not_above(values["sds_target"], values["sds_stock"], "sds_target")
    not_above(values["aps_target"], values["aps_stock"], "aps_target")
    return Stocks(**values)
