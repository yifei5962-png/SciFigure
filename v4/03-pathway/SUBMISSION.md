# 生物机制图与通路图

## 好任务

同一名称在不同区室或状态下可能指向不同对象，反向箭头会改变读者理解。

## 好作品

按物种、实体类别、规范名、状态、区室去重。逐条阅读原始论文图、图注和结果，建立别名表。分清同名基因和蛋白，未知状态显式写 unspecified。 安装 README 中的依赖后，从本目录运行最小示例。

    python -B scripts/compose.py examples/plan.json out

输入为真实材料、来源定位和图稿约束，输出可编辑矢量图、渲染及证据映射。已有底稿按指定对象局部修订。

## 好效果

合成案例核对两个区室和两类端点。互换激活边的首尾会触发方向错误。 这是本地合成数据上的功能测试。尚无与平台基础 Agent 的同案对照，正式分数和对照结果由平台评测。结构验证通过后仍需回读原文与成品。


## 本轮新增复核

检查同一物种和实体类别的别名冲突、关系词与符号冲突、否定和不确定提示。通过 object-index.csv 逐一核对每个 SVG 对象及原句。自动词表有限，遇到复杂否定须人工复读上下文。


## 本题执行入口 · V4

先逐页阅读主要证据和原图注，建立实体、状态、区室及证据表。按膜区与胞内层次排布分支，用带问号的虚线表示推断，平头线表示抑制，结合无箭头。证据写到具体图号、面板和原句，逐边检查作用主客体及限定条件。禁止把图面共现解释为调控。只表达原文概念。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/compose.py examples/advanced.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

连续多行依据可在 source 指定首行，through 指定末行。改写后的标签使用 source_terms 记录原文词组，并在 mapping_reason 中写明依据。必须另核对原始 PDF，禁止自行拼接互不相关的原句。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/03-pathway)
