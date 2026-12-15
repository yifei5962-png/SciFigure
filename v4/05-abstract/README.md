# 图形摘要

摘要把多项结果挤进一张图，最容易丢失对结论成立范围的说明。

只选一个研究问题、一项关键方法和一个原文支持的结论。建立问题、方法、结果和结论四段阅读顺序。

## 最小示例

从该目录运行。示例均为自拟合成输入，只展示工具接口。

    python -B scripts/compose.py examples/plan.json out

## 安装、输入与输出

依赖 Python 3.10+，可运行 python -m pip install "matplotlib>=3.6" "Pillow>=9" "PyMuPDF>=1.24"。安装覆盖输入字符的字体，如 Microsoft YaHei 或 Noto Sans CJK，缺字时改用已安装的完整字体。输出目录须可写。

输入为 examples/plan.json 及同目录 source.txt。source 用相对路径#L行号，term 为原文术语，默认为 label。figure.size_pt 为画布点数。节点 xy 指中心，wh 为尺寸，class 对应 palette。groups.rect 为左上角与宽高。edges 通过 from、to 指向节点，cue 是关系原词，可选 via 为折点，label_xy 为边标签中心。专用字段见 SKILL.md 和完整样例。

输出 figure.svg、figure.png、figure.pdf、model.json、audit.json、evidence.json 和 verification.json 等。示例结构节选为 {"errors": []}。无明确箭头的句子仍会提示人工判向。报错时回到原句，调整标签、留白或折点，再在新目录运行。局部改版可用下列命令在允许对象清单内比较两个模型渲染目录。

    python -B scripts/verify.py new --original old --allow a

已有 SVG 可用 python -B scripts/revise.py input.svg changes.json updated.svg。目标必须为唯一 ID 和已有属性或叶文字。changes.json 格式示例为 [{"id":"caption","key":"text","old":"A","new":"B","source":"brief.txt#L3","reason":"更正分组"}]。旧值按 XML 原始拼写匹配。产出新图及哈希变化日志。拒绝复杂活动内容，须另用可信渲染器导出并核对。程序不判断科学因果，也不代替视觉校样。

## 验证范围

在宽高比范围内导出摘要基础案例。从图注删除留出集限定词会被拒绝。 在正式任务中按 SKILL.md 使用原始文件并独立验证。局部示例不能代表平台评测成绩。


## 本轮新增复核

同时核对数值和量纲、阅读先后。检查 caption.txt 与原句的限定条件，实看 thumbnail-gray.png 确认缩略灰度下主张可辨。自定义阅读顺序须在 custom_reading_order 写明理由。

## 论文原页定位

有 PDF 时先运行 python -B scripts/source_page.py paper.pdf 3 excerpt，末尾可追加 x0 y0 x1 y1 四个未旋转页坐标，单位为点。依赖 PyMuPDF 1.24+。输入物理页从 1 开始。保留 locator.json、source.txt、excerpt.png，将文件散列、页码、边界框和行号传入证据链。逐一目视检查 cut_words、分栏、图号、图例、误差线及上标。影印页须用实际页图复核，不能把没有文本层当成没有数据。


## 本题执行入口 · V4

主图按问题、方法、实测结果、带范围的结论分四个角色，同一量在图和图注中使用一致的单位。结论节点标明适用范围。优先按真实材料嵌入原始数据小图和关键部件。箭头只表示有证据的关系，阅读次序须区别于因果。对照指定期刊的尺寸和分辨率复核。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/compose.py examples/advanced.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

连续多行依据可在 source 指定首行，through 指定末行。改写后的标签使用 source_terms 记录原文词组，并在 mapping_reason 中写明依据。必须另核对原始 PDF，禁止自行拼接互不相关的原句。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/05-abstract)


## 复现提示

将合成输入 examples/original.txt 复制为 input.svg，执行 python -B scripts/local_edit.py input.svg examples/revision.json fresh。只更改左侧色块。检查 diff.json 的 outside 应为空，右侧圆形保持不变。
