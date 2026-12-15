"""Bilingual teaching notes and substitutions from the latest report."""

import tkinter as tk
from tkinter import ttk

from utils.reporting import NAMES, label

from .widgets import PANEL, TEXT, card, wrapped

NOTES = (
    (("溶质守恒与单位", "Solute balance and units"),
     ("C₁V₁ = C₂V₂。用加入的母液浓度乘体积得到溶质量。计算 Tris-HCl 时，先把母液的 M 换算成 mM（×1000）；1 mL = 1000 μL。% w/v 表示每 100 mL 溶液所含溶质的克数；% v/v 表示每 100 mL 溶液所含液体的毫升数。",
      "C₁V₁ = C₂V₂. Stock concentration times added volume gives the solute amount. Convert Tris-HCl stock from M to mM (×1000) before dividing. 1 mL = 1000 μL. % w/v is grams per 100 mL of solution, and % v/v is milliliters per 100 mL of solution.")),
    (("体积守恒与批量配制", "Volume balance and batch size"),
     ("目标总体积等于单块体积 × 数量 ×（1 + 余量% ÷ 100）。水量等于目标总体积减去其余所有液体，包括 APS 和 TEMED。反向分析以输入的所有试剂体积之和为分母，保留各组分原始体积。",
      "Batch volume equals volume per gel × count × (1 + overage % ÷ 100). Water is the batch volume minus all other liquids, including APS and TEMED. Reverse analysis preserves the entered amounts and divides by their sum.")),
    (("%T、%C 与孔径", "%T, %C and pore size"),
     ("%T 是每 100 mL 配方中 Acr 和 Bis 的总克数。Acr 形成聚合物链，Bis 将链连接成网状结构。%C 为 Bis 占总单体质量的百分比，按 100 ÷（Acr:Bis 质量比中的前项 + 1）计算。固定配比的母液稀释后 %C 保持恒定。同一交联比例下，提高 %T 通常会缩小孔径，有利于分辨较小的蛋白质。",
      "%T is the total grams of Acr and Bis per 100 mL. Acrylamide forms polymer chains and Bis crosslinks them into a network. %C is the mass percentage of Bis among all monomers, calculated as 100 ÷ (Acr/Bis + 1). Diluting a premixed stock leaves %C constant. At a fixed crosslinker fraction, increasing %T generally reduces pore size and improves resolution for smaller proteins.")),
    (("APS 与 TEMED", "APS and TEMED"),
     ("APS 提供引发聚合的自由基，TEMED 加速自由基生成。自由基启动 Acr 与 Bis 的聚合和交联。试剂状态、温度和氧会影响聚合，计算模板中的默认终浓度可按所用试剂调整。",
      "APS supplies radicals that initiate polymerization, and TEMED accelerates radical formation. These radicals initiate Acr and Bis polymerization and crosslinking. Reagent condition, temperature, and oxygen affect polymerization. Template concentrations are editable.")),
    (("浓缩胶、分离胶与移动边界", "Stacking, resolving, and the moving boundary"),
     ("在不连续 Tris–甘氨酸 SDS-PAGE 中，pH 6.8 的低 %T 浓缩胶中，Cl⁻ 形成较快的前导边界，甘氨酸多以净电荷接近零的两性离子存在，形成较慢的尾随边界。带负电的 SDS–蛋白质复合物被压缩在二者之间。进入 pH 8.8 的分离胶后，甘氨酸的阴离子比例增加，迁移加快并超过蛋白质；复合物离开浓缩边界，在较致密的凝胶中主要按大小分离。",
      "In the low-%T stacking layer at pH 6.8, Cl⁻ is the fast leading ion while glycine is largely zwitterionic and forms a slower trailing boundary. Negatively charged SDS–protein complexes concentrate between them. In the resolving layer at pH 8.8, a larger fraction of glycine is anionic, so it accelerates and overtakes the protein complexes. The complexes unstack and separate mainly by size in the tighter gel matrix.")),
)


def show(parent, app):
    tr = app.tr
    block = card(parent)
    block.pack(fill="x", pady=(0, 12))
    ttk.Label(block, text=tr("当前配方的数值代入", "Substitutions for the current recipe"),
              style="CardTitle.TLabel").pack(anchor="w")
    if app.latest is None:
        wrapped(block, tr("计算配方后会在这里显示数值代入。", "Calculate a recipe to see the substitutions here.")).pack(fill="x")
    else:
        lines = []
        for recipe in app.latest.recipes:
            lines.append(label(recipe.gel, app.language))
            for key, formula in recipe.formulas:
                term = label(key, app.language) if key in NAMES else (
                    tr("总体积", "Total volume") if key == "volume" else tr("交联剂比例", "Crosslinker share"))
                lines.append(f"{term}   {formula}")
            lines.append("")
        body = tk.Text(block, height=len(lines) + 1, wrap="word", relief="flat",
                       bg=PANEL, fg=TEXT, padx=4, pady=6, highlightthickness=0,
                       font="TkDefaultFont")
        body.insert("1.0", "\n".join(lines).rstrip())
        body.configure(state="disabled")
        body.pack(fill="x", pady=(6, 0))
    for title, explanation in NOTES:
        block = card(parent)
        block.pack(fill="x", pady=(0, 8))
        ttk.Label(block, text=tr(*title), style="CardTitle.TLabel").pack(anchor="w")
        wrapped(block, tr(*explanation)).pack(fill="x", pady=(6, 0))
    references = card(parent)
    references.pack(fill="x")
    ttk.Label(references, text=tr("参考资料", "References"), style="CardTitle.TLabel").pack(anchor="w")
    wrapped(references, tr("Bio-Rad《Electrophoresis Guide》；NIOSH《Pocket Guide to Chemical Hazards: Acrylamide》。可在 README 中查看链接。",
                           "Bio-Rad Electrophoresis Guide and the NIOSH Pocket Guide entry for Acrylamide. Links are in the README.")).pack(fill="x", pady=(6, 0))
