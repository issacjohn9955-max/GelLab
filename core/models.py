"""Data types and units shared by the calculation and reporting layers."""

from dataclasses import dataclass
from decimal import Decimal as D

GELS = ("resolving", "stacking")
REAGENTS = ("water", "acr", "tris", "sds", "aps", "temed")
STOCK_FIELDS = (
    "acr_stock", "ratio", "tris_stock", "tris_target", "ph",
    "sds_stock", "sds_target", "aps_stock", "aps_target", "temed",
)


class InputError(ValueError):
    def __init__(self, field: str, reason: str):
        self.field = field
        self.reason = reason
        super().__init__(f"{field}: {reason}")


@dataclass(frozen=True)
class Stocks:
    acr_stock: D
    ratio: D
    tris_stock: D           # M
    tris_target: D          # mM
    ph: D
    sds_stock: D
    sds_target: D
    aps_stock: D
    aps_target: D
    temed: D                # % v/v


@dataclass(frozen=True)
class Reagent:
    key: str
    volume_ul: D
    stock: D | None = None  # M for Tris, % for the other stock solutions
    target: D | None = None # mM for Tris, % for the other targets
    actual: D | None = None
    ph: D | None = None
    ratio: D | None = None

    @property
    def identity(self) -> tuple:
        return self.key, self.stock, self.ph, self.ratio


@dataclass(frozen=True)
class Recipe:
    gel: str
    total_ul: D
    crosslink_percent: D
    rows: tuple[Reagent, ...]
    nominal_ul: D
    formulas: tuple[tuple[str, str], ...]
    warnings: tuple[tuple[str, str], ...]

    @property
    def actual_t(self) -> D:
        return self.rows[1].actual

    @property
    def delta_ul(self) -> D:
        return self.total_ul - self.nominal_ul

    @property
    def delta_t(self) -> D:
        return self.actual_t - self.rows[1].target


@dataclass(frozen=True)
class Report:
    mode: str
    recipes: tuple[Recipe, ...]
    combined: tuple[Reagent, ...] = ()
    combined_ul: D = D(0)
