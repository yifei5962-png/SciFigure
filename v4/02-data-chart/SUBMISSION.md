# 科研数据图表生成与编辑

## 好任务

折线看似合理，仍可能有数据点被移动、置信区间和标准差混用或坐标轴换了单位。

## 好作品

先建立原工作簿、工作表、单元格到长表记录 id 的映射。按图面分别记录 x、y 量纲和倍率，保留原始有效位。 安装 README 中的依赖后，从本目录运行最小示例。

    python -B scripts/bars.py examples/bars.json out

输入为真实材料、来源定位和图稿约束，输出可编辑矢量图、渲染及证据映射。已有底稿按指定对象局部修订。

## 好效果

12 个数据点和两条图例经 SVG 回读核验。3 条不对称区间正常生成，故意将 ms 改为 s 被拒绝。 这是本地合成数据上的功能测试。尚无与平台基础 Agent 的同案对照，正式分数和对照结果由平台评测。结构验证通过后仍需回读原文与成品。


## 本轮新增复核

区间图导出后运行 python -B scripts/bars.py examples/bars.json out --check。用真实输入替换示例路径。独立获取 SVG 绘图区，按轴范围反算柱基线、估计值及两个区间端点，并比对源表和导出散列。


## 本题执行入口 · V4

从原表确认量纲、变换、类别顺序和缺失值。折线和散点用 series.py，区间图用 bars.py，矩阵用 matrix.py。矩阵每格有 SVG ID、原始文本、映射色和行列位置。缺测单独标灰，不能按零值填色。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/matrix.py examples/matrix.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/02-data-chart)
