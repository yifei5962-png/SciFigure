# 实验装置与技术路线图

实验装置的信号走向与操作先后常被混画，少标一个接口会使读者误解连接。

分列装置拓扑和方法顺序。为每件部件分配稳定编号，逐条列明起止端口、传递介质与方向。

## 最小示例

从该目录运行。示例均为自拟合成输入，只展示工具接口。

    python -B scripts/compose.py examples/plan.json out

## 安装、输入与输出

依赖 Python 3.10+，可运行 python -m pip install "matplotlib>=3.6" "Pillow>=9" "PyMuPDF>=1.24"。安装覆盖输入字符的字体，如 Microsoft YaHei 或 Noto Sans CJK，缺字时改用已安装的完整字体。输出目录须可写。

输入为 examples/plan.json 及同目录 source.txt。source 用相对路径#L行号，term 为原文术语，默认为 label。figure.size_pt 为画布点数。节点 xy 指中心，wh 为尺寸，class 对应 palette。groups.rect 为左上角与宽高。edges 通过 from、to 指向节点，cue 是关系原词，可选 via 为折点，label_xy 为边标签中心。专用字段见 SKILL.md 和完整样例。

输出 figure.svg、figure.png、figure.pdf、model.json、audit.json、evidence.json 和 verification.json 等。示例结构节选为 {"errors": []}。无明确箭头的句子仍会提示人工判向。报错时回到原句，调整标签、留白或折点，再在新目录运行。局部改版可用下列命令在允许对象清单内比较两个模型渲染目录。

    python -B scripts/verify.py new --original old --allow a ab

已有 SVG 可用 python -B scripts/revise.py input.svg changes.json updated.svg。目标必须为唯一 ID 和已有属性或叶文字。changes.json 格式示例为 [{"id":"caption","key":"text","old":"A","new":"B","source":"brief.txt#L3","reason":"更正分组"}]。旧值按 XML 原始拼写匹配。产出新图及哈希变化日志。拒绝复杂活动内容，须另用可信渲染器导出并核对。程序不判断科学因果，也不代替视觉校样。

## 验证范围

光束及电压两段信号能从起点到达采集卡。改错探头输入介质会触发端口不兼容。 在正式任务中按 SKILL.md 使用原始文件并独立验证。局部示例不能代表平台评测成绩。
