# SciFigure 2.2

把科研材料中的实体、关系和数据组织为可编辑图稿，保留来源和变更记录。Agent 阅读原文并判断科学含义，脚本处理布局、绘制和可重复检查。适合关系图、流程图、静态 SVG 局部修订，以及已有数值的散点图与折线图。空间结构、复杂机制图和统计图的定制办法见 [SKILL.md](SKILL.md)。

本版从 2.1 继续开发。主要修复了左向和 ASCII 箭头的方向漏检、结果文件声明漏检及浮点溢出。新增从原 CSV 复算 SVG 数据点并核对图例的只读检查，修正对数刻度的字面公式问题。下列数据与图稿均为合成示例，无正式案例结果或平台评分。

## 安装与环境

保留 scripts 目录内的相对依赖。Python 3.9+、Matplotlib 3.6+、Pillow 9+。PyMuPDF 1.24+ 可选，用于 verify.py 的 PDF 复读。contract.py 和 revise.py 仅需 Python 标准库。脚本运行不调用外部服务。允许安装依赖时可执行

    python -m pip install "matplotlib>=3.6" "Pillow>=9"
    python -m pip install "PyMuPDF>=1.24"

所有示例命令从包根执行，Windows 也可用 py -3 代替 python。在只读安装环境，把输出路径改为可写工作目录。中文需覆盖图中字符的字体。Windows 可用 Microsoft YaHei，Linux 可用发行版的 fonts-noto-cjk 或文泉驿字体。TTC 字体在部分 Linux 环境显示为 Noto Sans CJK JP，使用前应目视核对中文字形。可列出本机 Matplotlib 可见的字体族

    python -B -c "from matplotlib import font_manager as f; print(sorted({x.name for x in f.fontManager.ttflist}))"

模型省略 font 时按候选顺序检查常规、粗体及标签字符覆盖。指定字体不可用或缺字将报错。此时设置已安装且有完整字符覆盖的字体，将 MPLCONFIGDIR 指到新的可写目录后重新运行。检查导出字形、标点和负号，SVG 在其他电脑上也需相应字体。包内不含字体或第三方二进制资源。

## 最小调用示例

    python -B scripts/figure.py examples/network.json net
    python -B scripts/verify.py net --sources examples

输入 [network.json](examples/network.json) 按 [brief.txt](examples/brief.txt) 的 15 行文字绘制 7 个节点、8 条关系。运行成功生成 net/figure.svg、figure.pdf、figure.png、model.json、audit.json 和 verification.json。SVG 的节点和边分组含稳定 ID 与 data-source，文字可编辑。PDF 和 PNG 从同一模型实际导出。定位会写入文件，避免在其中包含无关私密内容。

示意输出节选仅用于演示核验接口，实际报告还含文件摘要和证据定位

    {"issues": [], "png_px": [3375, 1725]}
    {"e4": {"locator": "brief.txt#L12", "line": "原始观测序列 → 残差估计", "direction": "aligned"}}

verify.py 的 --sources 指原材料根目录。相对路径#L行号定位到 UTF-8 文本行，记录原句和文件 SHA-256。仅当整行由两个可区分的原样标签和一个单向箭头构成时，自动比较 from、to。支持 →、←、->、<-、⟶、⟵、--> 和 <--。明确反向为 errors。多箭头、双向、关联、别名、重复端点、限定语或自然语言进入 manual。没有原文行号时另做来源复核。方向通过不能证明激活、抑制、因果或科学主张成立。

## 模型与局部修订

    python -B scripts/figure.py examples/demo.json run1
    python -B scripts/figure.py run1/model.json run2 --patch examples/edit.json
    python -B scripts/verify.py run2 --original run1 --allow d

示例 §1 为加速度和角速度两路信号，采样率来自 input.csv。§2 规定先对齐再提取特征，复核未通过则返回对齐。修订 §3 仅把节点 d 改为“时域特征提取”。两版保留 5 个节点、5 条边和 720 × 354 pt 画布。300 dpi 的 PNG 约 3000 × 1475 px。修改前后布局和路由应相同，changed_ids 应为 ["d"]，outside_box 应为 null。此示例的 § 定位需人工核实，未提供 --sources 时会提示 source text not supplied。修订边、颜色或布局时需另行确定允许区域。

以 [demo.json](examples/demo.json) 为模型参考，每个版本输出到新目录。

- size_pt 为画布宽高。原点在左上，向右和向下为正。dpi 默认 300，font_pt 默认 11。title、subtitle 可省略。palette 按顺序映射类别和六位十六进制 RGB 颜色。legend 默认开启。
- nodes、edges、groups 的每项均有全局唯一 ASCII id 和 source 定位。节点含 label、class，可带中心 xy、尺寸 wh、shape（box、ellipse、diamond）、value 和 unit。省略位置时按有向无环图排层。回路显式给 xy 和 via。分组含左上角及宽高 rect、成员 members 和 label。
- 边用 from、to 指向节点。kind 可为 flow、activate、inhibit、associate、uncertain 或 both。激活应补 label 区别于流程。via 是折点数组，label_xy 是文字中心。routing 默认 auto，遇阻优先找通道，再搜索矩形障碍图。orthogonal 尝试全图折线，direct 直连，显式 via 优先。wrap 默认按字体宽度换行。交叉、文本边界、分组、术语断行仍需目视复查。
- table 是相对 UTF-8 CSV，列为 id,class,value,unit。节点 row 绑定行键，表中类别、值与单位优先。修改导出的 source.csv 后，以同目录 model.json 重绘。表控字段不可用模型补丁修改。
- 补丁为对象数组，每项给 id、key、old、new 和 reason。科学变更还须提供 source。旧值不符则拒绝。保留全部版本的输入、审计和修订记录。

## 在原生 SVG 上保留式修订

    python -B scripts/revise.py original.svg changes.json revised.svg

例如原文为 <text id="t">A</text>，changes.json 可以写为

    [{"id":"t","key":"text","old":"A","new":"B","reason":"更正标签","source":"修订单第1条"}]

只处理可信的 UTF-8 静态 SVG，定位唯一 ID 的叶文字或脚本列出的单个属性。old 按源文件的转义字面值匹配，new 为普通文本。仅替换匹配区间，保留其余字节，另存 revised.changes.json。目标须为新文件。不要执行附件中的脚本。用可用渲染器分别打开原稿和修改稿，比较允许区域之外的像素，检查文字、图例、端点、遮挡和所有图层。安装 Inkscape 时可从修改件直接导出

    inkscape revised.svg --export-filename=revised.pdf
    inkscape revised.svg --export-dpi=300 --export-filename=revised.png

## 原始数据与图例检查

    python -B scripts/series.py examples/series.json chart
    python -B scripts/series.py examples/series.json chart --check

[points.csv](examples/points.csv) 每行一条测量，列为 id,series,x,y,x_unit,y_unit。稳定 id 以字母开头，系列与 palette 一一对应，单位和配置严格相同。默认 scatter，line 要求同系列 x 按原顺序严格递增。轴 scale 可为 linear 或以 10 为底的 log。limits 为原始数值，建议明确填写。marker_pt 默认 6，示例中用 3.4 减少靠近的点互相遮挡。最多 8 个系列。

导出 series.json、points.csv、mapping.json 与 SVG、PDF、PNG。绘制后自动复查，--check 可只读重验。示例应报告 12 条 CSV 记录、12 个 SVG 标记、2 个图例项。检查源表与副本摘要、行键和记录序号、原数值和单位、轴标签、图例文字、标记引用与填色。按 SVG 矩形绘图区和轴限独立复算标记中心，允许误差小于 0.01 pt。自动轴限取自 mapping.json。检查仅覆盖本脚本生成的单轴图，不解析任意 SVG 变换或独立验证所有刻度、连线路径、图例位置、PDF 和 PNG 的逐点数据。仍需目视检查边缘点、重叠、图例、刻度和单位。

修改 chart/points.csv 后以 chart/series.json 重绘到新目录。示例将 A2 的 78 改为 72，仅该点的映射和相关线段应更新。恢复原表后再交付。脚本不做统计推断、缺失值插补或误差线计算。

## 自检与维护

    python -B scripts/check.py
    python -B scripts/regression.py

两组离线测试使用临时目录。前者检查原稿修订、CSV 更新、SVG 其余字节保留和布局异常，故意产生一次 label overflow node-a。后者覆盖方向与歧义、文件声明、浮点溢出、局部像素差、线性与对数坐标、图例篡改、单位和数据变更。两组都应打印 PASS 并以 0 退出。更换依赖或扩展图元后重跑并检查画面。

对实际交付目录运行只读预检，将参数替换为原始 case.json、输出目录和实际全部相对文件名

    python -B scripts/contract.py CASE_JSON OUT_DIR figure.svg figure.pdf figure.png

脚本检查已有 result.json 的 case_id、顶层必需字段、基本类型、枚举、重复键及非有限数。支持 properties / required、required_fields、字段名列表和扁平字段表。合并命令行文件和结果中 figures、artifacts、deliverables、output_files、exports 下可识别的路径、格式键与嵌套文件表。兼容正反斜杠，拒绝绝对路径、越界、缺失和空文件，检查 SVG 根与 PDF、PNG 签名。来源、图注等元数据不视作交付路径。其他自定义字段仍需显式列出，嵌套约束和文件可打开性须另核。错误时退出 2，manual 列表须逐项处理。

figure.py、verify.py 或 contract.py 的成功退出仅代表相应检查范围内未报错。遇到缺件、歧义、导出失败时分别记录原因和影响。脚本不会代填固定格式 result.json。Agent 按当次要求组织真实结果、来源、状态和不确定性。


## 本轮新增复核

对最终 SVG 独立复读每条折线顶点、箭头三角形和抑制横杠，逐点与模型路由复算坐标比较。若几何偏离，定位到边 ID，回到底稿修正并重新导出。复杂变换须展开后另行比对。

## 论文原页定位

有 PDF 时先运行 python -B scripts/source_page.py paper.pdf 3 excerpt，末尾可追加 x0 y0 x1 y1 四个未旋转页坐标，单位为点。依赖 PyMuPDF 1.24+。输入物理页从 1 开始。保留 locator.json、source.txt、excerpt.png，将文件散列、页码、边界框和行号传入证据链。逐一目视检查 cut_words、分栏、图号、图例、误差线及上标。影印页须用实际页图复核，不能把没有文本层当成没有数据。


## 本题执行入口 · V4

先辨认原图的空间含义和箭头端点，列出固定位置、层级和不得改动的对象。逐个对照原文，再以不同缩放比例检查端点落点。编辑后比较锁定区域和源文件差异。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/figure.py examples/network.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/01-schematic)


## 复现提示

将合成输入 examples/original.txt 复制为 input.svg，执行 python -B scripts/local_edit.py input.svg examples/revision.json fresh。只更改左侧色块。检查 diff.json 的 outside 应为空，右侧圆形保持不变。
