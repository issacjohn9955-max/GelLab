"""Result tables, verification states, and a proportional volume chart."""

import tkinter as tk
from tkinter import font, ttk

from core.calculator import display, ml, percent_of
from utils.reporting import checks, headers, label, sections, table_rows, warning_text

from .widgets import COLORS, PANEL, TEXT, card, wrapped


def amount(value, unit):
    if unit == "auto":
        unit = "mL" if value >= 1000 else "μL"
    return f"{display(ml(value) if unit == 'mL' else value)} {unit}"


def chart(parent, rows, total, unit, tr):
    ttk.Label(parent, text=tr("体积比例", "Volume breakdown"),
              style="CardTitle.TLabel").pack(anchor="w", pady=(11, 4))
    canvas = tk.Canvas(parent, bg=PANEL, height=21, highlightthickness=0)
    canvas.pack(fill="x", pady=(1, 7))
    names = {"water": ("水", "Water"), "acr": ("Acr-Bis", "Acr-Bis"),
             "tris": ("Tris-HCl", "Tris-HCl"), "sds": ("SDS", "SDS"),
             "aps": ("APS", "APS"), "temed": ("TEMED", "TEMED")}
    color_by_key = dict(zip(names, COLORS))

    def draw(event):
        canvas.delete("all")
        position = 0.0
        for row in rows:
            width = event.width * float(percent_of(row.volume_ul, total)) / 100
            canvas.create_rectangle(position, 1, position + width, 20,
                                    fill=color_by_key[row.key], width=0)
            position += width
    canvas.bind("<Configure>", draw)

    legend = ttk.Frame(parent, style="Card.TFrame")
    legend.pack(fill="x")
    for column in range(3):
        legend.columnconfigure(column, weight=1, uniform="legend")
    occurrences = [row.key for row in rows]
    for index, row in enumerate(rows):
        item = ttk.Frame(legend, style="Card.TFrame")
        item.grid(row=index // 3, column=index % 3, sticky="nsew", padx=(0, 4), pady=2)
        key = tr(*names[row.key])
        if occurrences.count(row.key) > 1:
            if row.ph is not None:
                key += f" · {display(row.stock)} M / {display(row.ph)}"
            else:
                key += f" · {display(row.stock)}%"
                if row.ratio is not None:
                    key += f" ({display(row.ratio)}:1)"
        tk.Label(item, text="■", bg=PANEL, fg=color_by_key[row.key]).pack(side="left", anchor="n")
        wrapped(item, f"{key}\n{amount(row.volume_ul, unit)}  ·  "
                      f"{display(percent_of(row.volume_ul, total), 2)}%").pack(
                          side="left", fill="x", expand=True)


def render_section(parent, report, key, rows, total, recipe, unit, language, tr):
    frame = card(parent, 12)
    frame.pack(fill="both", expand=True)
    metrics = ttk.Frame(frame, style="Card.TFrame")
    metrics.pack(fill="x", pady=(0, 9))
    values = [(tr("总体积", "Total volume"), amount(total, unit))]
    if recipe:
        values.extend(((tr("总单体浓度", "Total monomer"), f"{display(recipe.actual_t, 4)}%T"),
                       (tr("交联剂比例", "Crosslinker share"), f"{display(recipe.crosslink_percent, 4)}%C")))
    items = []
    for column, (metric, value) in enumerate(values):
        item = ttk.Frame(metrics, style="Card.TFrame")
        item.grid(row=0, column=column, sticky="w", padx=(2, 6), pady=2)
        ttk.Label(item, text=metric, style="CardMuted.TLabel").pack(anchor="w")
        ttk.Label(item, text=value, style="Metric.TLabel").pack(anchor="w")
        items.append(item)
    for column in range(len(items)):
        metrics.columnconfigure(column, weight=1, uniform="metric")

    def layout_metrics(event):
        minimum = max(item.winfo_reqwidth() for item in items) + 8
        columns = min(len(items), max(1, event.width // minimum))
        for column in range(len(items)):
            active = column < columns
            metrics.columnconfigure(column, weight=int(active), uniform="metric" if active else "")
        for index, item in enumerate(items):
            item.grid_configure(row=index // columns, column=index % columns)

    metrics.bind("<Configure>", layout_metrics)
    split = report.mode == "reverse"
    if split:
        ttk.Label(frame, text=tr("原始配方体积与浓度核查", "Original volumes and concentration audit"),
                  style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))

    table_frame = ttk.Frame(frame, style="Card.TFrame")
    table_frame.pack(fill="x")
    table_frame.columnconfigure(0, weight=1)
    heading = headers(language, unit)
    table = ttk.Treeview(table_frame, columns=tuple(range(len(heading))),
                         show="headings", height=len(rows) + 1, selectmode="none")
    values_by_row = list(table_rows(rows, total, unit))
    measure = font.nametofont("TkDefaultFont", root=parent).measure
    for column, (title, values) in enumerate(zip(heading, zip(*values_by_row))):
        width = max(map(measure, (title, *values))) + 18
        table.heading(column, text=title, anchor="w")
        table.column(column, width=width, minwidth=width,
                     anchor="e" if column >= 5 else "w")
    table.tag_configure("stripe", background="#192739")
    table.tag_configure("total", background="#23384f", foreground=TEXT)
    for index, values in enumerate(values_by_row):
        kind = "total" if index == len(rows) else "stripe" if index % 2 else ""
        table.insert("", "end", values=values, tags=(kind,))
    table.grid(row=0, column=0, sticky="ew")
    scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=table.xview)
    table.configure(xscrollcommand=scroll.set)
    scroll.grid(row=1, column=0, sticky="ew")

    different = split and bool(recipe.delta_ul or recipe.delta_t)
    wrapped(frame, checks(report, recipe, language), "Warn.TLabel" if different else "OK.TLabel",
            padding=(0, 8, 0, 0)).pack(fill="x")
    if recipe:
        for warning in recipe.warnings:
            wrapped(frame, warning_text(*warning, language), "Warn.TLabel").pack(fill="x", pady=(3, 0))
    chart(frame, rows, total, unit, tr)


def render_report(parent, report, unit, language, tr):
    if len(report.recipes) == 1:
        render_section(parent, report, *next(sections(report)), unit, language, tr)
        return
    tabs = ttk.Notebook(parent)
    tabs.pack(fill="both", expand=True)
    for section in sections(report):
        container = ttk.Frame(tabs, padding=(0, 4, 0, 0))
        tabs.add(container, text=label(section[0], language))
        render_section(container, report, *section, unit, language, tr)
