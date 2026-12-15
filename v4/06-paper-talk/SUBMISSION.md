# 论文转学术 PPT

## 好任务

论文中的结论可能只对一个子集成立，抽取摘要后直接排版容易扩大结论范围。

## 好作品

通读正文、附录、图表及更正。按页引用原话，提取问题、方法、结果、局限并复查每个数值。 安装 README 中的依赖后，从本目录运行最小示例。

    python -B scripts/deck.py plan examples/plan.json

输入为实际研究材料、模板和页计划。此命令仅检查计划。按 README 继续用真实模板和必要的原稿运行，输出可编辑 PPTX、证据映射、备注和渲染检查。

## 好效果

四页合成论文案例能生成原生表格与备注。伪造 99 ms 引文会被拒绝。 这是本地合成数据上的功能测试。尚无与平台基础 Agent 的同案对照，正式分数和对照结果由平台评测。结构验证通过后仍需回读原文与成品。


## 本轮新增复核

核对正文、原生表格及标题的数量与单位。交付讲稿 rehearsal.md 和逐页证据，按真实论文页码复查。导出后重新提取 PDF 正文与表格，核对缺字、数值和页序。


## 本题执行入口 · V4

提取全文再选图。结果页可用 chart 将原始分类数据生成可编辑原生图表和内嵌工作簿，保留来源页、图表编号、单位、样本边界和限制。明确比较同一系列还是跨组差异。不可从趋势虚构显著性。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/deck.py plan examples/advanced.json

先用 plan 验证，再用 run 实际生成并用 preview 渲染。可编辑图表需要 openpyxl 和 python-pptx 1.0.2。chart 对象的 idx 为内容槽，file 为 UTF-8 CSV，首列类别，其他列名以空格及括号内单位结尾，kind 取 column 或 line。sha256 和 locator 指向实际源表，原稿已有图表的名称须对应 locator。重新打开时比较工作簿、类别和缓存值。只接受有更换授权的模板与底稿。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/06-paper-talk)
