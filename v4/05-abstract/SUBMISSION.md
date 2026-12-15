# 图形摘要

## 好任务

摘要把多项结果挤进一张图，最容易丢失对结论成立范围的说明。

## 好作品

只选一个研究问题、一项关键方法和一个原文支持的结论。建立问题、方法、结果和结论四段阅读顺序。 安装 README 中的依赖后，从本目录运行最小示例。

    python -B scripts/compose.py examples/plan.json out

输入为真实材料、来源定位和图稿约束，输出可编辑矢量图、渲染及证据映射。已有底稿按指定对象局部修订。

## 好效果

在宽高比范围内导出摘要基础案例。从图注删除留出集限定词会被拒绝。 这是本地合成数据上的功能测试。尚无与平台基础 Agent 的同案对照，正式分数和对照结果由平台评测。结构验证通过后仍需回读原文与成品。


## 本轮新增复核

同时核对数值和量纲、阅读先后。检查 caption.txt 与原句的限定条件，实看 thumbnail-gray.png 确认缩略灰度下主张可辨。自定义阅读顺序须在 custom_reading_order 写明理由。


## 本题执行入口 · V4

主图按问题、方法、实测结果、带范围的结论分四个角色，同一量在图和图注中使用一致的单位。结论节点标明适用范围。优先按真实材料嵌入原始数据小图和关键部件。箭头只表示有证据的关系，阅读次序须区别于因果。对照指定期刊的尺寸和分辨率复核。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/compose.py examples/advanced.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

连续多行依据可在 source 指定首行，through 指定末行。改写后的标签使用 source_terms 记录原文词组，并在 mapping_reason 中写明依据。必须另核对原始 PDF，禁止自行拼接互不相关的原句。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/05-abstract)
