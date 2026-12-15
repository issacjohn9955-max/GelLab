"""GelLab desktop shell and application state."""

from copy import deepcopy
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from core.calculator import calculate, display, ml
from core.models import GELS, REAGENTS, STOCK_FIELDS, InputError
from core.presets import builtins, default_payload, default_stocks
from core.validator import stocks_from
from utils.reporting import SAFETY, csv_text, label, localized, plain_text
from utils.storage import StorageError, Store, empty_state

from . import education_view
from .result_view import render_report
from .widgets import Scroller, card, configure, field, wrapped

PAGES = {
    "quick": ("快速配方", "Quick recipe"),
    "dual": ("双层计算", "Dual-layer gels"),
    "reverse": ("反向核查", "Reverse audit"),
    "advanced": ("高级参数", "Stock settings"),
    "library": ("配方与历史", "Recipes & history"),
    "education": ("计算原理", "Principles"),
}
DESCRIPTIONS = {
    "quick": ("SDS-PAGE 凝胶配制计算器", "SDS-PAGE Gel Preparation Calculator"),
    "dual": ("独立配方与批量试剂用量", "Separate recipes and combined reagent use"),
    "reverse": ("核对已有记录的实际体积与终浓度", "Audit recorded volumes and actual concentrations"),
    "advanced": ("分离胶与浓缩胶分别维护母液和聚合参数", "Manage stock and polymerization settings per layer"),
    "library": ("内置模板、自定义配方和本地记录", "Built-in templates, custom recipes, and local history"),
    "education": ("SDS-PAGE 的配方计算与分离机制", "SDS-PAGE recipe calculations and separation"),
}
FIELDS = {
    "gel": ("凝胶类型", "Gel type"),
    "target": ("凝胶浓度 (%T)", "Gel strength (%T)"),
    "volume": ("单块体积 (mL)", "Volume per gel (mL)"),
    "count": ("凝胶数量", "Gel count"),
    "extra": ("配制余量 (%)", "Overage (%)"),
    "unit": ("优先显示单位", "Preferred volume unit"),
    "input_unit": ("原始体积单位", "Recorded volume unit"),
    "acr_stock": ("Acr-Bis 母液 (%T)", "Acr-Bis stock (%T)"),
    "ratio": ("Acr:Bis 质量比", "Acr:Bis mass ratio"),
    "tris_stock": ("Tris-HCl 母液 (M)", "Tris-HCl stock (M)"),
    "tris_target": ("Tris-HCl 终浓度 (mM)", "Tris-HCl final (mM)"),
    "ph": ("Tris-HCl 母液 pH", "Tris-HCl stock pH"),
    "sds_stock": ("SDS 母液 (% w/v)", "SDS stock (% w/v)"),
    "sds_target": ("SDS 终浓度 (% w/v)", "SDS final (% w/v)"),
    "aps_stock": ("APS 母液 (% w/v)", "APS stock (% w/v)"),
    "aps_target": ("APS 终浓度 (% w/v)", "APS final (% w/v)"),
    "temed": ("TEMED 终体积分数 (% v/v)", "TEMED final (% v/v)"),
}
DISCLAIMER = (
    "GelLab 按现状提供，不作任何明示或默示保证。使用软件及其计算结果的风险由使用者自行承担。"
    "在适用法律允许的最大范围内，作者及版权持有人对因使用本软件、依赖其结果或无法使用本软件"
    "而产生的索赔、损失、损害或其他责任概不负责。"
    "\n\n实验前请独立核对配方、单位和试剂浓度，并遵循所在实验室的安全规范。",
    "GelLab is provided as is, without express or implied warranties. Use the software and its results at your own risk. "
    "To the fullest extent permitted by applicable law, the authors and copyright holders disclaim liability "
    "for claims, losses, damages, or other liability arising from use of the software, reliance on its results, "
    "or inability to use it."
    "\n\nVerify recipes, units, and reagent concentrations independently before running an experiment, "
    "and follow your laboratory's safety procedures.",
)
REASONS = {
    "precision": ("请输入至多 28 位有效数字。", "Enter up to 28 significant digits."),
    "magnitude": ("数值量级超出计算范围（10⁻²⁴ 至小于 10²⁵）。", "Magnitude is outside the supported range (10⁻²⁴ to below 10²⁵)."),
    "numeric": ("请输入数值，单位已单独标注。", "Enter a number. The unit is shown separately."),
    "finite": ("请输入有限数值。", "Enter a finite number."),
    "positive": ("必须大于 0。", "Must be greater than zero."),
    "nonnegative": ("必须大于或等于 0。", "Must be zero or greater."),
    "above_stock": ("目标浓度超过母液浓度。", "The target exceeds the stock concentration."),
    "ph_range": ("请输入 0 到 14 之间的 pH。", "Enter a pH in the range 0 to 14."),
    "percent_range": ("体积百分比须在 0 到 100 之间。", "Volume percentage must be between 0 and 100."),
    "negative_water": ("其他试剂体积之和超过目标总体积，请调整终浓度或母液浓度。", "Other reagents exceed the target volume. Adjust the final or stock concentrations."),
    "integer": ("请输入正整数。", "Enter a positive integer."),
    "check": ("数值校验失败，请检查输入。", "Numerical verification failed. Check the inputs."),
    "unit": ("请选择 μL 或 mL。", "Select μL or mL."),
}


class App:
    def __init__(self, root, store=None):
        self.root = root
        self.store = store if store is not None else Store()
        try:
            self.state = self.store.read()
        except StorageError as exc:
            self.state = empty_state()
            root.after_idle(lambda error=str(exc): self.storage_error(error))
        self.language = "en" if self.state.get("language") == "en" else "zh"
        self.page = "quick"
        self.active_gel = {"quick": "resolving", "reverse": "resolving"}
        self.settings = {
            gel: self.variables({**default_stocks(gel), **self.state["settings"].get(gel, {})})
            for gel in GELS
        }
        self.advanced_draft = None
        self.batch = {mode: self.variables({"count": "1", "extra": "0"}) for mode in ("quick", "dual")}
        self.layers = {
            mode: {gel: self.variables({key: val for key, val in
                                        default_payload(mode, gel)["layers"][gel].items()
                                        if key != "stocks"}) for gel in GELS}
            for mode in ("quick", "dual", "reverse")
        }
        self.audit = {}
        for gel in GELS:
            default = default_payload("reverse", gel)
            self.audit[gel] = {
                "volumes": self.variables(default["volumes"] if gel == "resolving" else dict.fromkeys(REAGENTS, "0")),
                "stocks": self.variables(default_stocks(gel)),
                "unit": tk.StringVar(root, "μL"),
            }
        self.unit = "auto"
        self.latest = None
        self.result = None
        self.result_payload = None
        self.last_payload = None
        self.date = tk.StringVar(root)
        self.export_buttons = []
        self.trace_handles = []
        self.result_panel = None
        self.notice_after = None
        configure(root)
        screen_width, screen_height = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{min(1450, screen_width - 38)}x{min(920, screen_height - 80)}")
        root.minsize(790, 560)
        self.show("quick")
        self.run(record=False)

    def tr(self, zh, en):
        return localized((zh, en), self.language)

    def variables(self, values):
        return {key: tk.StringVar(self.root, value) for key, value in values.items()}

    @staticmethod
    def read_vars(variables):
        return {key: var.get() for key, var in variables.items()}

    def watch(self, var):
        if any(watched is var for watched, _ in self.trace_handles):
            return
        token = var.trace_add("write", self.mark_pending)
        self.trace_handles.append((var, token))

    def mark_pending(self, *_args):
        if self.result is not None:
            self.result = None
            self.result_payload = None
            self.update_report(status=self.tr("参数已修改，请重新计算。", "Parameters changed. Calculate to refresh."))

    def show(self, page):
        if self.notice_after is not None:
            self.root.after_cancel(self.notice_after)
            self.notice_after = None
        old_page = self.page
        if old_page != page:
            if old_page == "advanced":
                self.advanced_draft = None
            self.result = None
            self.result_payload = None
        self.page = page
        self.result_panel = None
        self.export_buttons = []
        for var, token in self.trace_handles:
            var.trace_remove("write", token)
        self.trace_handles.clear()
        for child in self.root.winfo_children():
            child.destroy()
        self.root.title(f"GelLab — {self.tr(*DESCRIPTIONS['quick'])}")
        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)
        shell.rowconfigure(0, weight=1)
        shell.columnconfigure(1, weight=1)
        nav = ttk.Frame(shell, style="Nav.TFrame", padding=(13, 21))
        nav.grid(row=0, column=0, sticky="ns")
        ttk.Label(nav, text="GelLab", style="Brand.TLabel").pack(anchor="w", padx=8)
        ttk.Label(nav, text="SDS-PAGE", style="NavMuted.TLabel").pack(anchor="w", padx=9, pady=(0, 24))
        for key, title in PAGES.items():
            ttk.Button(nav, text=self.tr(*title), style="ActiveNav.TButton" if page == key else "Nav.TButton",
                       command=lambda selected=key: self.navigate(selected)).pack(fill="x", pady=2)
        ttk.Frame(nav, style="Nav.TFrame").pack(fill="both", expand=True)
        ttk.Button(nav, text=self.tr("English", "简体中文"), style="Nav.TButton",
                   command=self.toggle_language).pack(fill="x")
        main = ttk.Frame(shell, padding=(17, 15))
        main.grid(row=0, column=1, sticky="nsew")
        main.rowconfigure(2, weight=1)
        main.columnconfigure(0, weight=1)
        ttk.Label(main, text=self.tr(*PAGES[page]), style="Title.TLabel").grid(sticky="w")
        wrapped(main, self.tr(*DESCRIPTIONS[page]), "Muted.TLabel").grid(sticky="ew", pady=(3, 11))
        self.notice = wrapped(main, "", "Muted.TLabel")
        self.notice.grid(row=3, column=0, sticky="ew")
        self.scroller = Scroller(main)
        self.scroller.grid(row=2, column=0, sticky="nsew")
        body = self.scroller.body
        if page in ("quick", "dual", "reverse"):
            self.build_calculation(body)
        elif page == "advanced":
            self.build_advanced(body)
        elif page == "library":
            self.build_library(body)
        else:
            education_view.show(body, self)
        self.scroller.enable_wheel()

    def navigate(self, page):
        if page == self.page:
            return
        self.show(page)
        if page in ("quick", "dual", "reverse"):
            self.run(record=False)

    def status(self, message):
        if self.notice_after is not None:
            self.root.after_cancel(self.notice_after)
        self.notice.configure(text=message)
        self.notice_after = self.root.after(4200, self.clear_status)

    def clear_status(self):
        self.notice_after = None
        self.notice.configure(text="")

    def toggle_language(self):
        self.language = "en" if self.language == "zh" else "zh"
        try:
            self.state = self.store.change(lambda state: state.update(language=self.language))
        except StorageError as exc:
            self.storage_error(exc)
        self.show(self.page)
        if self.page in ("quick", "dual", "reverse") and self.result is None:
            self.run(record=False)

    def field(self, parent, row, key, var, values=None, title=None, watch=True):
        widget = field(parent, row, title if title is not None else self.tr(*FIELDS[key]), var, values)
        if watch:
            self.watch(var)
        return widget

    def picker(self, parent, row, key, items, current, handler):
        var = tk.StringVar(self.root, items[current])
        box = self.field(parent, row, key, var, tuple(items.values()), watch=False)
        box.configure(state="readonly")
        box.selection_var = var
        box.bind("<<ComboboxSelected>>", lambda _: handler(tuple(items)[box.current()]))
        return box

    def form(self, parent, title):
        group = card(parent)
        group.pack(fill="x", pady=(0, 9))
        ttk.Label(group, text=title, style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 7))
        return group

    def stock_fields(self, group, rows, variables, start=1, watch=True):
        for index, key in enumerate(rows, start):
            values = ("29:1", "37.5:1", "19:1") if key == "ratio" else None
            self.field(group, index, key, variables[key], values, watch=watch)

    def choose_gel(self, gel):
        self.active_gel[self.page] = gel
        self.show(self.page)
        self.run(record=False)

    def choose_unit(self, unit):
        self.unit = unit
        self.update_report()

    def build_calculation(self, body):
        body.columnconfigure(1, weight=1)
        pane = ttk.Frame(body, width=272)
        pane.grid(row=0, column=0, sticky="new", padx=(0, 12))
        results = ttk.Frame(body)
        results.grid(row=0, column=1, sticky="new")
        mode = self.page
        gel = self.active_gel.get(mode)
        parameters = self.form(pane, self.tr("实验参数", "Experiment settings"))
        if mode != "dual":
            self.picker(parameters, 1, "gel", {key: label(key, self.language) for key in GELS},
                        gel, self.choose_gel)
        if mode == "quick":
            for index, key in enumerate(("target", "volume"), 2):
                self.field(parameters, index, key, self.layers[mode][gel][key])
            self.field(parameters, 4, "acr_stock", self.settings[gel]["acr_stock"])
        elif mode == "reverse":
            self.field(parameters, 2, "target", self.layers[mode][gel]["target"],
                       title=self.tr("标称浓度 (%T)", "Nominal strength (%T)"))
            self.field(parameters, 3, "volume", self.layers[mode][gel]["volume"],
                       title=self.tr("标称体积 (mL)", "Nominal volume (mL)"))
        if mode != "reverse":
            self.field(parameters, 5, "count", self.batch[mode]["count"])
            self.field(parameters, 6, "extra", self.batch[mode]["extra"], ("0", "5", "10"))
        self.picker(parameters, 7, "unit", {"auto": self.tr("自动", "Auto"), "μL": "μL", "mL": "mL"},
                    self.unit, self.choose_unit)
        controls = ttk.Frame(pane)
        controls.pack(fill="x", pady=(0, 9))
        ttk.Button(controls, text=self.tr("计算", "Calculate"), style="Accent.TButton",
                   command=self.run).pack(side="left", fill="x", expand=True)
        if mode == "quick":
            ttk.Button(controls, text=self.tr("高级参数", "Stock settings"),
                       command=lambda: self.navigate("advanced")).pack(side="left", padx=(6, 0))
        if mode == "dual":
            for key in GELS:
                layer = self.form(pane, label(key, self.language))
                for index, field_name in enumerate(("target", "volume"), 1):
                    self.field(layer, index, field_name, self.layers[mode][key][field_name])
            ttk.Button(pane, text=self.tr("高级参数", "Stock settings"),
                       command=lambda: self.navigate("advanced")).pack(fill="x", pady=(0, 8))
        if mode == "reverse":
            original = self.form(pane, self.tr("原始加入体积", "Original volumes"))
            audit = self.audit[gel]
            self.picker(original, 1, "input_unit", {"μL": "μL", "mL": "mL"}, audit["unit"].get(),
                        lambda unit: audit["unit"].set(unit))
            self.watch(audit["unit"])
            for index, key in enumerate(REAGENTS, 2):
                short = {"acr": "Acr-Bis", "tris": "Tris-HCl", "sds": "SDS", "aps": "APS", "temed": "TEMED"}
                self.field(original, index, key, audit["volumes"][key],
                           title=short.get(key, label(key, self.language)))
            stock_controls = self.form(pane, self.tr("原始配方母液", "Recorded stock solutions"))
            self.stock_fields(stock_controls, ("acr_stock", "ratio", "tris_stock", "ph", "sds_stock", "aps_stock"),
                              audit["stocks"])
        help_card = card(pane, 12)
        help_card.pack(fill="x", pady=(0, 8))
        ttk.Label(help_card, text=self.tr("实验安全", "Laboratory safety"),
                  style="CardTitle.TLabel").pack(anchor="w")
        wrapped(help_card, self.tr(*SAFETY), "Warn.TLabel").pack(fill="x", pady=(4, 0))
        ttk.Button(help_card, text=self.tr("免责声明", "Disclaimer"), width=0,
                   command=self.show_disclaimer).pack(anchor="w", pady=(8, 0))

        ttk.Label(results, text=self.tr("配方结果", "Recipe results"), style="Title.TLabel").pack(anchor="w")
        toolbar = ttk.Frame(results)
        toolbar.pack(fill="x", pady=(6, 8))
        for pair, action in (
            (("复制", "Copy"), self.copy_result), (("CSV", "CSV"), lambda: self.export("csv")),
            (("文本", "Text"), lambda: self.export("txt")), (("存为配方", "Save recipe"), self.save_recipe),
        ):
            button = ttk.Button(toolbar, text=self.tr(*pair), command=action, width=0)
            self.export_buttons.append(button)

        def layout_toolbar(event):
            required = sum(button.winfo_reqwidth() + 5 for button in self.export_buttons)
            columns = 4 if event.width >= required else 2
            for index, button in enumerate(self.export_buttons):
                button.grid(row=index // columns, column=index % columns, sticky="w", padx=(0, 5), pady=2)

        for index, button in enumerate(self.export_buttons):
            button.grid(row=0, column=index, sticky="w", padx=(0, 5), pady=2)
        toolbar.bind("<Configure>", layout_toolbar)
        self.result_panel = ttk.Frame(results)
        self.result_panel.pack(fill="x", pady=(0, 8))
        self.update_report()

    def payload(self):
        mode = self.page
        gel = self.active_gel.get(mode, "resolving")
        layer_keys = GELS if mode == "dual" else (gel,)
        payload = {"mode": mode, "gel": gel, "layers": {}}
        for key in layer_keys:
            stock_vars = self.audit[key]["stocks"] if mode == "reverse" else self.settings[key]
            payload["layers"][key] = {
                **self.read_vars(self.layers[mode][key]), "stocks": self.read_vars(stock_vars),
            }
        if mode == "reverse":
            payload.update(input_unit=self.audit[gel]["unit"].get(),
                           volumes=self.read_vars(self.audit[gel]["volumes"]))
        else:
            payload.update(self.read_vars(self.batch[mode]))
        return payload

    def error_message(self, error):
        if error.field in FIELDS:
            name = self.tr(*FIELDS[error.field])
        elif error.field == "temed":
            name = "TEMED"
        else:
            name = label(error.field, self.language)
        layer = f"{label(error.gel, self.language)} / " if hasattr(error, "gel") else ""
        return f"{layer}{name}  ·  {self.tr(*REASONS[error.reason])}"

    def run(self, record=True):
        data = self.payload()
        try:
            report = calculate(data)
        except InputError as exc:
            self.result = None
            self.result_payload = None
            self.update_report(status=self.error_message(exc), invalid=True)
            return
        self.result = self.latest = report
        self.result_payload = self.last_payload = data
        self.update_report()
        if record:
            try:
                stocks = {key: layer["stocks"] for key, layer in data["layers"].items()} if self.page != "reverse" else None
                self.state = self.store.record(data, stocks)
                self.status(self.tr("已保存至本地历史。", "Saved to local history."))
            except StorageError as exc:
                self.storage_error(exc)

    def update_report(self, status=None, invalid=False):
        if self.result_panel is None:
            return
        for child in self.result_panel.winfo_children():
            child.destroy()
        for button in self.export_buttons:
            button.state(["!disabled"] if self.result else ["disabled"])
        if self.result:
            render_report(self.result_panel, self.result, self.unit, self.language, self.tr)
        else:
            frame = card(self.result_panel)
            frame.pack(fill="x")
            wrapped(frame, status or self.tr("等待计算。", "Ready to calculate."),
                    "Error.TLabel" if invalid else "CardMuted.TLabel").pack(fill="x")
        self.scroller.enable_wheel()

    def show_disclaimer(self):
        messagebox.showinfo(self.tr("免责声明", "Disclaimer"), self.tr(*DISCLAIMER), parent=self.root)

    def storage_error(self, exc):
        messagebox.showerror("GelLab", self.tr("本地数据操作失败。", "Local data operation failed.") +
                             f"\n\n{self.store.path}\n{exc}", parent=self.root)

    def copy_result(self):
        if self.result:
            self.root.clipboard_clear()
            self.root.clipboard_append(plain_text(self.result, self.language, self.unit))
            self.status(self.tr("完整配方已复制。", "Full recipe copied."))

    def write_file(self, kind, text, stem="GelLab"):
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=f".{kind}",
                                            initialfile=f"{stem}.{kind}", filetypes=[(kind.upper(), f"*.{kind}")])
        if path:
            try:
                with Path(path).open("w", encoding="utf-8-sig" if kind == "csv" else "utf-8", newline="") as file:
                    file.write(text)
                self.status(self.tr("导出完成。", "Export complete."))
            except OSError as exc:
                messagebox.showerror("GelLab", str(exc), parent=self.root)

    def export(self, kind):
        if self.result:
            text = (csv_text([("", self.result)], self.language, self.unit) if kind == "csv"
                    else plain_text(self.result, self.language, self.unit))
            self.write_file(kind, text)

    def build_advanced(self, parent):
        if self.advanced_draft is None:
            self.advanced_draft = {key: self.variables(self.read_vars(self.settings[key])) for key in GELS}
        for column, gel in enumerate(GELS):
            parent.columnconfigure(column, weight=1, uniform="layers")
            panel = ttk.Frame(parent)
            panel.grid(row=0, column=column, sticky="new", padx=(0, 10) if column == 0 else 0)
            block = self.form(panel, label(gel, self.language))
            self.stock_fields(block, STOCK_FIELDS, self.advanced_draft[gel], watch=False)
            actions = ttk.Frame(panel)
            actions.pack(fill="x")
            ttk.Button(actions, text=self.tr("应用设置", "Apply settings"), style="Accent.TButton",
                       command=lambda key=gel: self.apply_settings(key)).pack(side="left", padx=(0, 7))
            ttk.Button(actions, text=self.tr("恢复默认", "Restore defaults"),
                       command=lambda key=gel: self.restore_settings(key)).pack(side="left")
        info = card(parent)
        info.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        wrapped(info, self.tr("质量比可输入 37.5:1 或简写为 37.5。应用设置后会保存到本机，并用于快速配方和双层计算。",
                              "Enter the mass ratio as 37.5:1 or use 37.5 as shorthand. Applying settings saves them locally for Quick recipe and Dual-layer gels.")).pack(fill="x")
        self.advanced_error = wrapped(info, "", "Error.TLabel")
        self.advanced_error.pack(fill="x")

    def restore_settings(self, gel):
        for key, value in default_stocks(gel).items():
            self.advanced_draft[gel][key].set(value)
        self.advanced_error.configure(text="")

    def apply_settings(self, gel):
        values = self.read_vars(self.advanced_draft[gel])
        try:
            stocks_from(values)
            self.state = self.store.change(lambda state: state["settings"].update({gel: values}))
        except InputError as exc:
            self.advanced_error.configure(text=self.error_message(exc))
        except StorageError as exc:
            self.storage_error(exc)
        else:
            for key, value in values.items():
                self.settings[gel][key].set(value)
            self.advanced_error.configure(text="")
            self.status(self.tr("设置已保存。", "Settings saved."))

    def preset_name(self, title, initial=""):
        while True:
            name = simpledialog.askstring(title, self.tr("输入配方名称", "Enter a recipe name"),
                                          initialvalue=initial, parent=self.root)
            if name is None:
                return None
            if name.strip() and len(name.strip()) <= 100:
                return name.strip()
            messagebox.showinfo("GelLab", self.tr("名称须为 1–100 个字符。", "Use a name with 1–100 characters."),
                                parent=self.root)

    def save_recipe(self):
        payload = self.result_payload if self.result_payload is not None else (
            self.last_payload if self.page == "library" else None)
        if payload is None:
            return
        name = self.preset_name(self.tr("保存配方", "Save recipe"), self.payload_name(payload))
        if name:
            try:
                self.state = self.store.save_preset(name, payload)
                if self.page == "library":
                    self.show(self.page)
                self.status(self.tr("配方已保存。", "Recipe saved."))
            except StorageError as exc:
                self.storage_error(exc)

    def payload_name(self, payload, report=None):
        report = report if report is not None else calculate(payload)
        return " + ".join(f"{display(recipe.actual_t, 3)}% {label(recipe.gel, self.language)}"
                          for recipe in report.recipes)

    def load_payload(self, payload):
        try:
            calculate(payload)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.storage_error(exc)
            return
        mode, gel = payload["mode"], payload["gel"]
        if mode not in ("quick", "dual", "reverse"):
            return
        if mode != "dual":
            self.active_gel[mode] = gel
        for key, layer in payload["layers"].items():
            for name in ("target", "volume"):
                self.layers[mode][key][name].set(layer[name])
            stock_vars = self.audit[key]["stocks"] if mode == "reverse" else self.settings[key]
            for name in STOCK_FIELDS:
                stock_vars[name].set(layer["stocks"][name])
        if mode == "reverse":
            self.audit[gel]["unit"].set(payload["input_unit"])
            for key in REAGENTS:
                self.audit[gel]["volumes"][key].set(payload["volumes"][key])
        else:
            for key in ("count", "extra"):
                self.batch[mode][key].set(payload[key])
        self.show(mode)
        self.run(record=False)

    def refresh_store(self):
        try:
            self.state = self.store.read()
        except StorageError as exc:
            self.storage_error(exc)

    def build_library(self, body):
        self.refresh_store()
        library = card(body)
        library.pack(fill="x", pady=(0, 10))
        ttk.Label(library, text=self.tr("配方库", "Recipe library"),
                  style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))
        self.preset_tree = self.list_table(library, (
            ("name", self.tr("配方名称", "Recipe name"), 300),
            ("source", self.tr("来源", "Source"), 130),
        ), 7)
        self.builtin_payloads = {}
        for key, concentration, gel, payload in builtins():
            self.builtin_payloads[key] = payload
            self.preset_tree.insert("", "end", iid=key, values=(
                f"{concentration}% {label(gel, self.language)}", self.tr("内置", "Built-in")))
        for key, entry in self.state["presets"].items():
            self.preset_tree.insert("", "end", iid=key, values=(
                entry.get("name", key), self.tr("自定义", "Custom")))
        actions = ttk.Frame(library, style="Card.TFrame")
        actions.pack(fill="x", pady=(7, 0))
        buttons = []
        for text, action in (
            (self.tr("载入", "Load"), "load"), (self.tr("复制", "Duplicate"), "duplicate"),
            (self.tr("重命名", "Rename"), "rename"), (self.tr("删除", "Delete"), "delete"),
        ):
            button = ttk.Button(actions, text=text, width=0, command=lambda key=action: self.preset_action(key))
            button.pack(side="left", padx=(0, 5))
            buttons.append(button)
        if self.last_payload:
            ttk.Button(actions, text=self.tr("保存最近配方", "Save latest recipe"),
                       width=0, command=self.save_recipe).pack(side="left")

        def selection(_event=None):
            selected = self.preset_tree.selection()
            editable = bool(selected and selected[0] not in self.builtin_payloads)
            for number, button in enumerate(buttons):
                enabled = bool(selected) and (number < 2 or editable)
                button.state(["!disabled"] if enabled else ["disabled"])
        self.preset_tree.bind("<<TreeviewSelect>>", selection)
        self.preset_tree.bind("<Double-1>", lambda _: self.preset_action("load"))
        selection()

        history = card(body)
        history.pack(fill="x")
        ttk.Label(history, text=self.tr("计算历史", "Calculation history"),
                  style="CardTitle.TLabel").pack(anchor="w")
        date_bar = ttk.Frame(history, style="Card.TFrame")
        date_bar.pack(fill="x", pady=(6, 8))
        ttk.Label(date_bar, text=self.tr("日期", "Date"), style="CardMuted.TLabel").pack(side="left", padx=(0, 5))
        dates = sorted({entry.get("time", "")[:10] for entry in self.state["history"]
                        if entry.get("time")}, reverse=True)
        self.all_dates = self.tr("所有日期", "All dates")
        if self.date.get() not in dates:
            self.date.set(self.all_dates)
        selector = ttk.Combobox(date_bar, textvariable=self.date, values=(self.all_dates, *dates),
                                state="readonly", width=15)
        selector.pack(side="left")
        selector.bind("<<ComboboxSelected>>", lambda _: self.fill_history())
        ttk.Button(date_bar, text=self.tr("导出当前日期范围 CSV", "Export filtered CSV"),
                   command=self.export_history).pack(side="left", padx=(6, 0))
        self.history_tree = self.list_table(history, (
            ("time", self.tr("本地时间", "Local time"), 220),
            ("mode", self.tr("功能", "Mode"), 130),
            ("recipe", self.tr("配方", "Recipe"), 250),
            ("total", self.tr("总体积 (mL)", "Total volume (mL)"), 130),
        ), 6)
        self.history_tree.bind("<Double-1>", lambda _: self.open_history())
        ttk.Button(history, text=self.tr("查看所选记录", "View selected record"),
                   command=self.open_history).pack(anchor="w", pady=(7, 0))
        self.history_hint = wrapped(history, "")
        self.history_hint.pack(fill="x", pady=(5, 0))
        self.fill_history()

    @staticmethod
    def list_table(parent, columns, height):
        holder = ttk.Frame(parent, style="Card.TFrame")
        holder.pack(fill="x")
        holder.columnconfigure(0, weight=1)
        tree = ttk.Treeview(holder, columns=[key for key, _, _ in columns], show="headings",
                            selectmode="browse", height=height)
        for key, title, width in columns:
            tree.heading(key, text=title, anchor="w")
            tree.column(key, width=width, minwidth=95)
        tree.grid(row=0, column=0, sticky="ew")
        scroll = ttk.Scrollbar(holder, orient="vertical", command=tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(holder, orient="horizontal", command=tree.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        tree.configure(yscrollcommand=scroll.set, xscrollcommand=horizontal.set)
        return tree

    def preset_action(self, action):
        selected = self.preset_tree.selection()
        if not selected:
            return
        key = selected[0]
        builtin = key in self.builtin_payloads
        if builtin:
            payload = self.builtin_payloads[key]
            name = self.preset_tree.item(key, "values")[0]
        else:
            entry = self.state["presets"].get(key, {})
            payload, name = entry.get("payload"), entry.get("name", key)
        if action == "load":
            self.load_payload(deepcopy(payload))
            return
        try:
            if action == "duplicate":
                new_name = self.preset_name(self.tr("复制配方", "Duplicate recipe"),
                                            name + self.tr("（副本）", " (copy)"))
                if not new_name:
                    return
                self.state = self.store.save_preset(new_name, payload)
            elif builtin:
                return
            elif action == "rename":
                new_name = self.preset_name(self.tr("重命名配方", "Rename recipe"), name)
                if not new_name:
                    return
                self.state = self.store.rename(key, new_name)
            elif action == "delete":
                if not messagebox.askyesno("GelLab", self.tr(f"删除配方「{name}」？", f"Delete recipe “{name}”?"),
                                           parent=self.root):
                    return
                self.state = self.store.delete(key)
            self.show("library")
        except StorageError as exc:
            self.storage_error(exc)

    def fill_history(self):
        self.history_rows = {}
        self.history_tree.delete(*self.history_tree.get_children())
        skipped = 0
        for entry in reversed(self.state["history"]):
            timestamp = entry.get("time", "")
            if self.date.get() != self.all_dates and not timestamp.startswith(self.date.get()):
                continue
            try:
                payload = entry["payload"]
                report = calculate(payload)
                recipe_name = self.payload_name(payload, report)
                mode_name = self.tr(*PAGES[payload["mode"]])
                key = entry["id"]
            except (ValueError, TypeError, KeyError, AttributeError):
                skipped += 1
                continue
            self.history_rows[key] = (entry, report)
            total = report.combined_ul if report.combined else report.recipes[0].total_ul
            self.history_tree.insert("", "end", iid=key, values=(
                timestamp.replace("T", " "), mode_name, recipe_name, display(ml(total))))
        count = len(self.history_rows)
        message = self.tr(f"{count} 条记录", "1 record" if count == 1 else f"{count} records")
        if skipped:
            message += self.tr(f" · {skipped} 条记录无法读取。", f" · {skipped} unreadable records.")
        self.history_hint.configure(text=message)

    def open_history(self):
        selection = self.history_tree.selection()
        if selection:
            entry, _ = self.history_rows[selection[0]]
            self.load_payload(deepcopy(entry["payload"]))

    def export_history(self):
        if not self.history_rows:
            self.status(self.tr("该日期范围没有记录。", "No records for this date range."))
            return
        records = [(entry["time"], report) for entry, report in self.history_rows.values()]
        self.write_file("csv", csv_text(records, self.language), "GelLab-history")
