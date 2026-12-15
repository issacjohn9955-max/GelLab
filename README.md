# GelLab

[English](#english) · [简体中文](#简体中文)

## English

GelLab is an offline **SDS-PAGE gel preparation calculator** for laboratory use. It calculates single- and dual-layer recipes, scales batches, and audits existing recipes. It also includes a recipe library and calculation history. The interface opens in Simplified Chinese and can switch to English. GelLab runs locally and uses only the Python standard library.

### Installation and launch

Use Python 3.10 or later with Tkinter (Tk 8.6 or later).

- **macOS, including Apple Silicon.** Install [Python from python.org](https://www.python.org/downloads/macos/). Extract the whole project and double-click `run.command`, or run `./run.command` from the project directory.
- **Windows.** Install Python from python.org with the Tcl/Tk component enabled. Run `py -3 main.py` from the project directory.
- **Linux.** Install Python with Tkinter. On Debian and Ubuntu, the usual package is `python3-tk`. Run `python3 main.py` from the project directory in a desktop session.

Run `python3 -m tkinter` to check whether Tkinter can open a window. On Windows, use `py -3 -m tkinter`.

### Use GelLab

| Page | What to do |
| --- | --- |
| Quick recipe | Choose resolving or stacking gel. Enter %T, volume per gel in mL, gel count, overage, and Acr-Bis stock concentration, then select **Calculate**. Enter 10 for 10%, and enter 0 for no overage. |
| Dual-layer gels | Enter %T and volume per gel for each layer, then set the shared gel count and overage. The results show both layer recipes and combined reagent use. Stocks with different Tris-HCl concentrations or pH values stay separate, as do Acr-Bis stocks with different mass ratios. |
| Reverse audit | Enter the nominal %T and volume, choose a unit for the recorded volumes, and enter the recorded reagent amounts and stock concentrations. The output shows the recorded volumes, calculated final concentrations, and deviations from the nominal values. The selected input unit applies to every recorded reagent volume. Changing it changes how those numbers are interpreted. The resolving gel page opens with a nominal 4 mL example. |
| Stock settings | Configure the stocks, final concentrations, and pH separately for each gel type. Choose a 29:1, 37.5:1, or 19:1 Acr:Bis ratio, or enter a custom ratio. Select **Restore defaults** to fill in the preset values, then **Apply settings** to save. Changes to the Acr-Bis stock concentration on the Quick recipe page are saved when you select **Calculate**. |
| Recipes & history | Use the built-in 5% stacking gel and 8%, 10%, 12%, and 15% resolving gel templates. Load, duplicate, rename, or delete custom recipes. Each successful calculation records the local timestamp. Reopen a record to restore its inputs or filter by date and export the matching records. |
| Principles | See the reagent equations with values substituted from the last successful calculation, along with an explanation of SDS-PAGE stacking and separation. |

The results table shows both μL and mL. Selecting a preferred unit moves its column first and uses it for volumes in the proportion chart. Auto selects units for individual volume labels. Scroll the table horizontally in a narrow window. **Copy** copies the full recipe. CSV uses UTF-8 with a BOM and text export uses UTF-8. Dual-layer exports include both recipes and the combined reagent totals.

Select **Save recipe** to store the current inputs. Calculation history and custom recipes share a local JSON file containing the recipe inputs and stock settings. Copy this file to make a backup.

| Platform | Local data file |
| --- | --- |
| macOS | `~/Library/Application Support/GelLab/gellab.json` |
| Windows | `%LOCALAPPDATA%\GelLab\gellab.json` |
| Linux | `${XDG_DATA_HOME:-~/.local/share}/GelLab/gellab.json` |

### Calculations and validation

- **Solute balance.** In `C₁V₁ = C₂V₂`, divide the final concentration by the stock concentration and multiply by the total target volume. Convert Tris-HCl stock from M to mM before calculating. Acr-Bis, SDS, and APS concentrations use w/v. TEMED uses v/v.
- **%T and %C.** %T is the total grams of Acr and Bis per 100 mL. %C is the mass percentage of Bis among all monomers, calculated as `100 ÷ (Acr/Bis + 1)`. Changing the amount of a premixed stock changes %T while its %C stays fixed.
- **Batch volume and water.** Multiply the volume per gel by the gel count and by `1 + overage ÷ 100`. The water volume is the batch volume minus all other liquids, including APS and TEMED. GelLab verifies final concentrations from unrounded volumes.
- **Reverse audit.** The sum of the recorded volumes is the denominator for calculating actual final concentrations. The audit reports the differences in volume (μL) and %T (percentage points).
- **Precision.** GelLab uses 80-digit Decimal calculations and exact fractions at the zero-water boundary. It rounds when displaying or exporting results, with more decimal places available in exports. Small nonzero values may use scientific notation. Summing displayed values can differ from the displayed total in the last digit.
- **Input checks.** GelLab checks that stock concentrations are positive, targets are within their stock concentration limits, gel counts are positive integers, batch volumes are positive, and water volumes are nonnegative. It flags volumes under 1 μL and %T outside the usual reference ranges of 6–20% for resolving gels and 3–6% for stacking gels.
- **Lab safety.** Unpolymerized acrylamide is neurotoxic. Follow your lab procedures for acrylamide, APS, TEMED, and waste. Consult the relevant safety data sheets and reagent instructions to confirm polymerization conditions. The default recipes are editable. [NIOSH acrylamide guidance](https://www.cdc.gov/NIOSH/NPG/npgd0012.html)

For details on %T, %C, pore size, and the discontinuous buffer system, see the [Bio-Rad Electrophoresis Guide](https://www.bio-rad.com/webroot/web/pdf/lsr/literature/Bulletin_6040.pdf) and the [Laemmli gel system reference](https://www.bmbio.com/img/product/SE400_410.pdf#page=37).

### Run tests

```sh
python3 -m unittest discover -s tests -v
```

The tests cover both default recipes, a three-gel batch with 10% overage, reverse audits, reagent grouping across layers, the zero-water boundary, invalid input, exports, and JSON storage.

### Optional packaging

Build on the target operating system and architecture. On Apple Silicon, use arm64 Python. You can pass `--target-architecture arm64` to PyInstaller.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --windowed --onedir --name GelLab --add-data "LICENSE:." --add-data "README.md:." main.py
```

On macOS, the app is `dist/GelLab.app`. On Windows, you can run the install and build commands with `.venv\Scripts\python.exe`. On Linux, omit `--windowed` and launch `dist/GelLab/GelLab`. Installing PyInstaller generally requires internet access. The packaged app calculates recipes offline. [PyInstaller documentation](https://pyinstaller.org/en/stable/usage.html)

### Project layout

```text
GelLab/
├── main.py                 Desktop application entry point
├── run.command             macOS launcher
├── requirements.txt
├── core/                   Calculations, validation, models, and built-in presets
├── gui/                    Tkinter interface, results, and principles
├── utils/                  JSON storage, tables, and exports
└── tests/                  unittest acceptance and regression tests
```

### License

GelLab is published by [issacjohn9955-max](https://github.com/issacjohn9955-max) under the [MIT License](LICENSE). Keep the original copyright and license notices when copying or redistributing the software or substantial portions of it.

### Disclaimer

GelLab is provided as is, without express or implied warranties. Use the software and its calculation results at your own risk. To the fullest extent permitted by applicable law, the authors and copyright holders disclaim liability for claims, losses, damages, or other liability arising from use of the software, reliance on its results, or inability to use it. Verify recipes, units, and reagent concentrations independently before running an experiment, and follow your laboratory's safety procedures. See [LICENSE](LICENSE) for the MIT terms.

### GitHub distribution

Include `LICENSE` and this README with the bilingual disclaimer in every GitHub source archive and binary release. The PyInstaller command above bundles both files. Keep English before Simplified Chinese in release notes and download instructions.

## 简体中文

GelLab 是面向实验室的 **SDS-PAGE 凝胶配制计算器**。它支持单层与双层配方、批量配制、原配方反向核查、配方库和计算历史。界面默认使用简体中文，可切换英文。程序在本机离线运行，运行时只使用 Python 标准库。

### 安装与启动

需要 Python 3.10 或更高版本，以及 Tkinter（Tk 8.6 或更高版本）。

- **macOS（含 Apple Silicon）**：可安装 [python.org 的 macOS Python](https://www.python.org/downloads/macos/)。解压完整项目后双击 `run.command`，也可以在项目目录中执行 `./run.command`。
- **Windows**：安装 python.org 的 Python，启用安装器中的 Tcl/Tk 组件。在项目目录执行 `py -3 main.py`。
- **Linux**：安装带 Tkinter 的 Python。Debian/Ubuntu 上通常由 `python3-tk` 提供。在桌面会话的项目目录执行 `python3 main.py`。

运行 `python3 -m tkinter` 可检查 Tkinter 能否打开窗口。Windows 上可使用 `py -3 -m tkinter`。

### 使用方法

| 页面 | 操作 |
| --- | --- |
| 快速配方 | 选择分离胶或浓缩胶，输入 %T、单块体积（mL）、数量、余量和 Acr-Bis 母液浓度，再点「计算」。输入 10 表示 10%，余量 0 表示按标称体积配制。 |
| 双层计算 | 分别输入两层的 %T 与单块体积，设置两层共用的数量和余量。结果分为分离胶、浓缩胶和试剂消耗汇总三个标签页。母液浓度或 pH 不同的 Tris-HCl 会分开统计，Acr:Bis 比例不同的母液也会分开。 |
| 反向核查 | 输入标称 %T、标称体积和原始配方的各试剂体积，选择原始体积单位，按实际记录填写母液。计算后可在输出中查看原始体积与实际终浓度，以及实际值减标称值的差。左侧原始体积的单位适用于该组的所有体积字段；改变单位会改变对所填数字的解释。分离胶页面预填 4 mL 实验指导书核查示例。 |
| 高级参数 | 分别为两种胶维护母液、终浓度和 pH。Acr:Bis 可选 29:1、37.5:1、19:1，也可直接输入其他质量比。点「恢复默认」填入该层的默认值，再点「应用设置」保存。快速配方中修改的 Acr-Bis 母液浓度也会随一次正式计算保存。 |
| 配方与历史 | 提供 5% 浓缩胶及 8%、10%、12%、15% 分离胶模板。自定义配方可以载入、复制、重命名和删除。点「计算」会产生一条带本地时间的历史记录。打开记录会恢复原参数，按日期筛选后可以导出该日期的记录。 |
| 计算原理 | 查看最近一次成功计算的每种试剂公式和数值代入，并阅读 SDS-PAGE 浓缩与分离机制。 |

结果表同时提供 μL 和 mL。选定单位可将对应列放在前面，并用该单位显示比例图中的体积；自动模式会为主要体积标签逐项选择单位。较窄的窗口可横向滚动结果表。点「复制」可复制完整配方，CSV 为带 BOM 的 UTF-8，文本为 UTF-8。双层导出包含两层配方和汇总。

点「存为配方」可保存当前参数快照。历史和自定义配方采用单个 JSON 文件，包含配方输入和母液设置。备份时可复制该数据文件。

| 系统 | 本地数据文件 |
| --- | --- |
| macOS | `~/Library/Application Support/GelLab/gellab.json` |
| Windows | `%LOCALAPPDATA%\GelLab\gellab.json` |
| Linux | `${XDG_DATA_HOME:-~/.local/share}/GelLab/gellab.json` |

### 计算原理与校验

- **溶质守恒**。\(C_1V_1=C_2V_2\)。用终浓度除以母液浓度，再乘目标总体积。Tris-HCl 母液的 M 先乘 1000 转为 mM。Acr-Bis、SDS 和 APS 的浓度按 w/v 计，TEMED 的添加比例按 v/v 计。
- **%T 和 %C**。%T 是单位体积内 Acr 与 Bis 的总质量百分比（g/100 mL）。%C 是 Bis 占总单体的质量百分比，等于 `100 ÷ (Acr/Bis + 1)`。对固定比例母液，改变加入量会改变 %T，%C 保持恒定。
- **总体积和水量**。单块体积乘数量，再乘 `1 + 余量 ÷ 100`。水补足其余试剂与目标总体积之间的差额；计算包括 APS 和 TEMED。配方会用未舍入体积反算终浓度。
- **反向分析**。以各原始体积的总和求实际终浓度，同时报告体积差（μL）和 %T 差（百分点）。
- **精度**。内部用 80 位精度的 Decimal 运算，并用精确分数判断水量边界。界面与导出仅在呈现时舍入，导出采用比界面更多的小数位。微量非零结果可用科学计数法表示。逐行显示的舍入值相加时，最后一位可能与显示总计不同。
- **参数检查**。母液浓度须大于零，目标终浓度须在母液允许范围内，数量须为正整数，总体积须为正，水量须非负。软件对低于 1 μL 的加液量和偏离常用 %T 参考范围的配方给出提示。参考范围为分离胶 6–20%T 和浓缩胶 3–6%T。
- **实验安全**。未聚合丙烯酰胺具有神经毒性。遵守实验室关于 APS、TEMED、丙烯酰胺及废弃物的规定，查阅所用试剂的安全数据表和说明书，并据此确认聚合参数。默认值为可编辑的计算模板。[NIOSH 丙烯酰胺资料](https://www.cdc.gov/NIOSH/NPG/npgd0012.html)

关于 %T、%C、凝胶孔径与不连续缓冲系统，可参阅 [Bio-Rad Electrophoresis Guide](https://www.bio-rad.com/webroot/web/pdf/lsr/literature/Bulletin_6040.pdf) 和 [Laemmli 凝胶系统参考](https://www.bmbio.com/img/product/SE400_410.pdf#page=37)。

### 运行测试

```sh
python3 -m unittest discover -s tests -v
```

测试覆盖两种默认配方、3 块分离胶加 10% 余量、反向核查、双层合并规则、零水量边界、异常输入、导出和本地 JSON 数据保存。

### 可选打包

在目标操作系统和架构上执行打包。macOS Apple Silicon 上使用 arm64 Python，可加入 `--target-architecture arm64`。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --windowed --onedir --name GelLab --add-data "LICENSE:." --add-data "README.md:." main.py
```

macOS 产物为 `dist/GelLab.app`。Windows 上可通过 `.venv\Scripts\python.exe` 执行安装与打包命令。Linux 上可省略 `--windowed` 并启动 `dist/GelLab/GelLab`。安装 PyInstaller 通常需要联网，打包后的应用计算仍在本机离线执行。[PyInstaller 官方用法](https://pyinstaller.org/en/stable/usage.html)

### 项目结构

```text
GelLab/
├── main.py                 GUI 入口
├── run.command             macOS 启动脚本
├── requirements.txt
├── core/                   计算、校验、数据模型、内置模板
├── gui/                    Tkinter 界面、结果与教学页
├── utils/                  JSON 存储、表格与导出
└── tests/                  unittest 验收与回归测试
```

### 开源协议

GelLab 由 [issacjohn9955-max](https://github.com/issacjohn9955-max) 发布，采用 [MIT License](LICENSE)。复制或再分发本软件或其实质性部分时，请保留原作者的版权声明和许可文本。

### 免责声明

GelLab 按现状提供，不作任何明示或默示保证。使用软件及其计算结果的风险由使用者自行承担。在适用法律允许的最大范围内，作者及版权持有人对因使用本软件、依赖其结果或无法使用本软件而产生的索赔、损失、损害或其他责任概不负责。实验前请独立核对配方、单位和试剂浓度，并遵循所在实验室的安全规范。MIT 许可条款见 [LICENSE](LICENSE)。

### GitHub 分发

每个 GitHub 源码包和二进制发布包均须附带 `LICENSE` 和含双语免责声明的本 README。上面的 PyInstaller 命令会将这两个文件打包。发布说明和下载说明统一采用英文在前、简体中文在后。
