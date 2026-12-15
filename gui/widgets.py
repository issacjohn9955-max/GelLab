"""Shared ttk styles and widgets."""

import tkinter as tk
from tkinter import ttk
from tkinter import font

BG = "#101725"
PANEL = "#162131"
INPUT = "#101a29"
EDGE = "#293c51"
TEXT = "#edf4ff"
MUTED = "#abbcd2"
ACCENT = "#63dce8"
GREEN = "#7de4b2"
AMBER = "#ffca83"
RED = "#ff9eaa"
NAV = "#121e2e"
COLORS = ("#5a91e2", "#62dbe8", "#aa9afa", "#74e4b1", "#f4bc76", "#f48f9c")


def configure(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    base = font.nametofont("TkDefaultFont")
    base.configure(size=12)
    root.configure(bg=BG)
    style.configure(".", background=BG, foreground=TEXT, font=base)
    for name, bg in (("Card", PANEL), ("Nav", NAV)):
        style.configure(f"{name}.TFrame", background=bg)
        style.configure(f"{name}.TLabel", background=bg, foreground=TEXT)
    style.configure("Title.TLabel", font=(base.actual("family"), 25, "bold"))
    style.configure("Brand.TLabel", background=NAV, foreground=ACCENT,
                    font=(base.actual("family"), 25, "bold"))
    style.configure("CardTitle.TLabel", background=PANEL, font=(base.actual("family"), 15, "bold"))
    style.configure("Metric.TLabel", background=PANEL, foreground=TEXT,
                    font=(base.actual("family"), 21, "bold"))
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("CardMuted.TLabel", background=PANEL, foreground=MUTED)
    style.configure("NavMuted.TLabel", background=NAV, foreground=MUTED)
    for key, color in (("OK", GREEN), ("Warn", AMBER), ("Error", RED)):
        style.configure(f"{key}.TLabel", background=PANEL, foreground=color)
    style.configure("TButton", background="#223449", bordercolor=EDGE, lightcolor="#223449",
                    darkcolor="#223449", foreground=TEXT, padding=(11, 7), relief="flat")
    style.map("TButton", background=[("active", "#30506b"), ("disabled", "#1c2a3d")],
              foreground=[("disabled", "#8495ab")])
    style.configure("Accent.TButton", background=ACCENT, foreground="#0b2432",
                    bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
    style.map("Accent.TButton", background=[("active", "#a2eff3")])
    for name, bg, fg in (("Nav", NAV, MUTED), ("ActiveNav", "#223b50", ACCENT)):
        style.configure(f"{name}.TButton", background=bg, foreground=fg,
                        padding=(12, 10), anchor="w", borderwidth=0)
        style.map(f"{name}.TButton", background=[("active", "#2b4860")], foreground=[("active", TEXT)])
    style.configure("TEntry", fieldbackground=INPUT, insertcolor=TEXT, foreground=TEXT,
                    bordercolor=EDGE, lightcolor=INPUT, darkcolor=INPUT, padding=6)
    style.map("TEntry", bordercolor=[("focus", ACCENT)])
    style.configure("TCombobox", fieldbackground=INPUT, background="#223449", foreground=TEXT,
                    arrowcolor=ACCENT, insertcolor=TEXT, bordercolor=EDGE, padding=5)
    style.map("TCombobox", fieldbackground=[("readonly", INPUT)], foreground=[("readonly", TEXT)])
    root.option_add("*TCombobox*Listbox.background", INPUT)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", "#30506b")
    style.configure("Treeview", fieldbackground=INPUT, background=INPUT, foreground=TEXT,
                    borderwidth=0, rowheight=29)
    style.map("Treeview", background=[("selected", "#304e69")], foreground=[("selected", TEXT)])
    style.configure("Treeview.Heading", background="#253850", foreground=TEXT, padding=(6, 8),
                    relief="flat")
    style.map("Treeview.Heading", background=[("active", "#2d4560")])
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", background=NAV, foreground=MUTED, padding=(10, 7))
    style.map("TNotebook.Tab", background=[("selected", "#223b50")],
              foreground=[("selected", ACCENT)])
    for axis in ("Vertical", "Horizontal"):
        style.configure(f"{axis}.TScrollbar", background="#334b66", troughcolor=INPUT,
                        bordercolor=INPUT, arrowcolor=MUTED)
    style.configure("TSeparator", background=EDGE)


def card(parent, padding=14):
    return ttk.Frame(parent, style="Card.TFrame", padding=padding)


def wrapped(parent, text="", style="CardMuted.TLabel", padding=0):
    label = ttk.Label(parent, text=text, style=style, justify="left", padding=padding, wraplength=250)
    label.bind("<Configure>", lambda event: label.configure(wraplength=max(60, event.width)))
    return label


class Scroller(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, bg=BG, borderwidth=0, highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.body = ttk.Frame(self.canvas)
        self.window = self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", self._resize)
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(self.window, width=event.width))

    def _resize(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def enable_wheel(self):
        def bind_children(widget):
            vertically_scrollable = isinstance(widget, ttk.Treeview) and widget.cget("yscrollcommand")
            if not vertically_scrollable and not widget.bind("<MouseWheel>"):
                for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                    widget.bind(event, self.wheel)
            for child in widget.winfo_children():
                bind_children(child)
        bind_children(self.canvas)
        bind_children(self.body)

    def wheel(self, event):
        if event.num == 4:
            step = -1
        elif event.num == 5:
            step = 1
        elif event.delta:
            magnitude = max(1, abs(event.delta) // 120)
            step = -magnitude if event.delta > 0 else magnitude
        else:
            return None
        self.canvas.yview_scroll(step, "units")
        return "break"


def field(parent, row, text, var, values=None):
    label = ttk.Label(parent, text=text, style="CardMuted.TLabel", wraplength=164)
    label.grid(row=row, column=0, sticky="w", padx=(0, 8), pady=4)
    if values:
        widget = ttk.Combobox(parent, textvariable=var, values=values, width=10)
    else:
        widget = ttk.Entry(parent, textvariable=var, width=10)
    widget.grid(row=row, column=1, sticky="ew", pady=4)
    parent.columnconfigure(1, weight=1)
    return widget
