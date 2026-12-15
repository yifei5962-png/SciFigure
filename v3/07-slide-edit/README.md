# 学术 PPT 生成与编辑

在组会前改一页结论时，需保留其余页面、引用与图表。

对起始稿盘点后定位到页、形状、段落和 run。锁定未授权页与术语，逐项比较修改前后的值。

## 最小示例

从该目录运行。示例均为自拟合成输入，只展示工具接口。

    python -B scripts/deck.py plan examples/plan.json

## 安装、输入与输出

运行环境为 Python 3.10+。安装 python -m pip install "python-pptx==1.0.2" lxml Pillow "PyMuPDF>=1.24"。运行时依赖 PowerPoint 或 LibreOffice 做真实渲染。未安装时仍能检查计划、输出 PPTX 与页级证据，需标明缺少预览。

最小检查使用自带 brief.txt 和 plan.json，示例输出 checked 4 pages。以下完整流程使用实际文件。先将样例目录复制成可写的 job，按任务把实际文件放入并更新 plan.json。提交包仅含文本。

    python -B scripts/deck.py extract job/paper.pdf pages.json
    python -B scripts/deck.py inspect job/template.pptx layouts.json
    python -B scripts/deck.py inspect job/original.pptx before.json
    python -B scripts/deck.py plan job/plan.json
    python -B scripts/deck.py run job/plan.json run1
    python -B scripts/deck.py preview run1

只执行与输入有关的盘点命令。plan 路径以计划文件所在目录为基准。PDF 用实际物理页，文本用换页符分页，均从 1 开始。evidence 的 quote 需能在原页去空白后找到。图表如无可提取正文，另存真实图注摘录并保留原件页码及截图位置。页计划不得靠虚构引文补齐。

build 模式从真实模板复制母版和主题，替换示例页。模板若把关键设计画在普通页而非母版上，使用 edit 保留原页。layout 是跨母版按顺序排列的零基序号。slots 键为 idx，值为文字。可选 table={“idx”:1,“rows”:[[“组别”,“数值”],[“A”,“3”]],“pt”:20}，输入 JSON 时用半角双引号。image 需提供 idx、file、sha256 和 locator，保持原图比例。原生图表需用源数据更新，不能用位图冒充。

edit 和 adapt 依赖 original，adapt 还需 template。原始页逐页对应。edits 的 id 是 shape_id，paragraph、run 和可选 cell 坐标从零开始。old 为原文，new 为新文，reason 为原因。update_notes 未启用时 notes 与原备注逐字一致。更换模板时检查布局类型、尺寸、字体和复杂对象，跨尺寸及外链依赖需单独处理。仅支持标准非加密无宏 PPTX。

输出目录必须是新的。run 生成 talk.pptx、before.json、after.json 和 evidence.json，后者含来源散列、时间区间及变更部件。preview 用 LibreOffice 转 PDF，或先用 PowerPoint 导出同目录 talk.pdf。每次改动后重新导出。生成 page-01.png 等和 render.json，包含每页字体、图像数及标题匹配状态。若标题不匹配，检查断字、字体及 PDF 文本层。不得把这些检查当成视觉或科学判断。

样例起始稿为四页，第四页 shape_id 2 的标题是“当前结果仅适用于室内样本”。请将示例定位值和原备注替换为自己原稿的盘点结果。

## 验证范围

四页样例仅改末页标题和备注，前面三页的盘点结果保持一致。取消授权页后同一修改被拒绝。 在正式任务中按 SKILL.md 使用原始文件并独立验证。局部示例不能代表平台评测成绩。


## 本轮新增复核

指定原稿页及对象后，比较修改前后所有未授权的形状和运行文本，报告误改。交付逐页排练稿 rehearsal.md，并复读 PDF 正文和表格。

## 论文原页定位

有 PDF 时先运行 python -B scripts/source_page.py paper.pdf 3 excerpt，末尾可追加 x0 y0 x1 y1 四个未旋转页坐标，单位为点。依赖 PyMuPDF 1.24+。输入物理页从 1 开始。保留 locator.json、source.txt、excerpt.png，将文件散列、页码、边界框和行号传入证据链。逐一目视检查 cut_words、分栏、图号、图例、误差线及上标。影印页须用实际页图复核，不能把没有文本层当成没有数据。
