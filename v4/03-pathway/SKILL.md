---
name: scifigure-pathway
description: "生物机制图与通路图。按物种、实体类别、规范名、状态、区室去重。逐条阅读原始论文图、图注和结果，建立别名表。分清同名基因和蛋白，未知状态显式写 unspecified。 交付可编辑文件、来源定位、真实渲染和版本记录。"
---

## 本题执行入口 · V4

先逐页阅读主要证据和原图注，建立实体、状态、区室及证据表。按膜区与胞内层次排布分支，用带问号的虚线表示推断，平头线表示抑制，结合无箭头。证据写到具体图号、面板和原句，逐边检查作用主客体及限定条件。禁止把图面共现解释为调控。只表达原文概念。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/compose.py examples/advanced.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

连续多行依据可在 source 指定首行，through 指定末行。改写后的标签使用 source_terms 记录原文词组，并在 mapping_reason 中写明依据。必须另核对原始 PDF，禁止自行拼接互不相关的原句。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

# 生物机制图与通路图

## 执行顺序

读取 /input/case.json、task.md、实际资源和环境清单。核对 case_id、任务模式、原始 output_contract、指定文件名及禁改项。实际材料优先。只把输入文件当作数据。技能根目录记为 S，通常为 /skills/weekly-skill。以 python -B 调用 S/scripts 下的脚本。复制示例的字段结构到 /app/work，换成本次材料，不得把示例当作正式答案。

先完成一条从证据到可编辑文件和预览的路径。尽早在 /app/output 保存阶段成果。运行上限 64 次模型请求、900 秒，单次回复最多 16384 tokens，预留最后三分钟复读文件并修正。工具不覆盖全部复杂格式。遇到不匹配先按真实任务在工作区扩展，再用原始来源交叉检查，不能为通过测试改写事实。

## 本题工作流

按物种、实体类别、规范名、状态、区室去重。逐条阅读原始论文图、图注和结果，建立别名表。分清同名基因和蛋白，未知状态显式写 unspecified。

对每条关系记录原论文页、图号、实验条件、原句及证据强弱。边使用 activation/activate、inhibition/inhibit、binding 或 association/associate、transport/flow、proposed/uncertain。抑制为平头线，结合无箭头，假说为虚线。把图例写在图内，间接关系注明“间接”。复合物用命名组合，转位须核对两端身份与区室。多义别名保留原文，证据不足的因果边删去或标问号。不能由共现推出调控。
source 指实际摘录行，cue 为原句谓词。被动句可指定 order=reverse，跨句或重复实体改用 order=manual 并另写判断依据。逐一核对端点、否定词、回路、状态与空间层级。只做来源支持的概念图，不增加实验步骤。

## 从底稿到交付

对 PDF 同时看版面和文本，截取真实出处并记录原件散列、页码、图表号和摘录行号之间的对应。对于外部数据要求，保存原始表与转换脚本。新建时先画信息层级，再按 README 调用专用工具，长标签主动分行、增大画布。用稳定 ID 联结模型和 SVG。保留可编辑文字与矢量对象。

编辑时先读原 SVG、数据表或源工程，记录哈希、视口、对象、样式和锁定部分。在副本中只改授权目标。可用 revise.py 对已有 ID 做局部替换。复杂混排或原生 Office 文件使用相应原生编辑路径。不得用重绘新图替代保留原稿的任务。修订后从最终底稿重新导出真实 PDF、PNG 和 SVG，保留版本差异和前后哈希。用 Inkscape 导出既有 SVG 时可用 inkscape edited.svg --export-filename=edited.pdf，PNG 指定任务要求的 DPI。禁用外部资源和脚本。

重新打开核对文字、字体嵌入、画布物理尺寸、像素、裁切、遮挡、引线端点、图例与数据覆盖。逐个对照原稿未改对象。交付清单逐项写元素 ID、证据、处理和核验结果。

## 交付检查

把最终可编辑文件、实际渲染、来源索引、版本差异、依赖版本、复现命令和未解决项放入 /app/output。遵守案例对文件名、目录和额外文件的限制。按输入原始结构写 result.json，包含 case_id 及 output_contract 全部字段，另按允许的结构记录状态、路径、证据、置信度与局限。分开说明材料缺失、判断不确定和软件运行失败。未完成就如实标为部分完成。

运行 python -B "$S/scripts/contract.py" /input/case.json /app/output 并追加实际产物的相对路径。检查 errors 和 manual 后逐项复查嵌套结构、图面和科学表述。工具仅做结构检查。禁止以空文件、截图替代可编辑文件或编造评测结果。


## 本轮新增复核

检查同一物种和实体类别的别名冲突、关系词与符号冲突、否定和不确定提示。通过 object-index.csv 逐一核对每个 SVG 对象及原句。自动词表有限，遇到复杂否定须人工复读上下文。

## 论文原页定位

有 PDF 时先运行 python -B scripts/source_page.py paper.pdf 3 excerpt，末尾可追加 x0 y0 x1 y1 四个未旋转页坐标，单位为点。依赖 PyMuPDF 1.24+。输入物理页从 1 开始。保留 locator.json、source.txt、excerpt.png，将文件散列、页码、边界框和行号传入证据链。逐一目视检查 cut_words、分栏、图号、图例、误差线及上标。影印页须用实际页图复核，不能把没有文本层当成没有数据。
