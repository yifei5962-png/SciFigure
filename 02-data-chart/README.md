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
