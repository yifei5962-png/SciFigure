# 科研数据图表生成与编辑

折线看似合理，仍可能有数据点被移动、置信区间和标准差混用或坐标轴换了单位。

先建立原工作簿、工作表、单元格到长表记录 id 的映射。按图面分别记录 x、y 量纲和倍率，保留原始有效位。

## 最小示例

从该目录运行。示例均为自拟合成输入，只展示工具接口。

    python -B scripts/bars.py examples/bars.json out

## 安装、输入与输出

依赖 Python 3.10+，可运行 python -m pip install "matplotlib>=3.6" "Pillow>=9" "PyMuPDF>=1.24"。安装覆盖输入字符的字体，如 Microsoft YaHei 或 Noto Sans CJK，缺字时改用已安装的完整字体。输出目录须可写。

另可执行以下折线示例，第二条为只读核验。

    python -B scripts/series.py examples/series.json line
    python -B scripts/series.py examples/series.json line --check

输入 UTF-8 CSV 和同目录 JSON。区间图列 id、label、low、value、high、unit、interval，limits 应包含零和所有区间。折线或散点列 id、series、x、y、x_unit、y_unit，series 需与 palette 一致。输出 figure.svg、figure.png、figure.pdf、mapping.json，折线另存 points.csv、series.json。示例输出 validated 3 records。源表和配置随映射一同保留。遇到非有限数、单位不一致或裁切先核对来源，不得静默删行。
已有 SVG 可用 python -B scripts/revise.py input.svg changes.json updated.svg。目标必须为唯一 ID 和已有属性或叶文字。changes.json 格式示例为 [{"id":"caption","key":"text","old":"A","new":"B","source":"brief.txt#L3","reason":"更正分组"}]。旧值按 XML 原始拼写匹配。产出新图及哈希变化日志。拒绝复杂活动内容，须另用可信渲染器导出并核对。程序不判断科学因果，也不代替视觉校样。

## 验证范围

12 个数据点和两条图例经 SVG 回读核验。3 条不对称区间正常生成，故意将 ms 改为 s 被拒绝。 在正式任务中按 SKILL.md 使用原始文件并独立验证。局部示例不能代表平台评测成绩。


## 本轮新增复核

区间图导出后运行 python -B scripts/bars.py examples/bars.json out --check。用真实输入替换示例路径。独立获取 SVG 绘图区，按轴范围反算柱基线、估计值及两个区间端点，并比对源表和导出散列。

## 论文原页定位

有 PDF 时先运行 python -B scripts/source_page.py paper.pdf 3 excerpt，末尾可追加 x0 y0 x1 y1 四个未旋转页坐标，单位为点。依赖 PyMuPDF 1.24+。输入物理页从 1 开始。保留 locator.json、source.txt、excerpt.png，将文件散列、页码、边界框和行号传入证据链。逐一目视检查 cut_words、分栏、图号、图例、误差线及上标。影印页须用实际页图复核，不能把没有文本层当成没有数据。
    
宽表可先运行 python -B scripts/wide.py examples/wide.json prepared。读取 CSV 或 XLSX（后者另装 openpyxl 并在 JSON 指定 sheet）。header_row 默认 1。把 prepared/points.csv 配到 series.py 的 table，保留 cells.json 的原始行列映射。公式、缺测与重复列名请先依据原件明确处理，不能自动补零。


## 本题执行入口 · V4

从原表确认量纲、变换、类别顺序和缺失值。折线和散点用 series.py，区间图用 bars.py，矩阵用 matrix.py。矩阵每格有 SVG ID、原始文本、映射色和行列位置。缺测单独标灰，不能按零值填色。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/matrix.py examples/matrix.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/02-data-chart)


## 复现提示

将合成输入 examples/original.txt 复制为 input.svg，执行 python -B scripts/local_edit.py input.svg examples/revision.json fresh。只更改左侧色块。检查 diff.json 的 outside 应为空，右侧圆形保持不变。
