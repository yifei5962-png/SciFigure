# 学术 PPT 生成与编辑

## 好任务

在组会前改一页结论时，需保留其余页面、引用与图表。

## 好作品

对起始稿盘点后定位到页、形状、段落和 run。锁定未授权页与术语，逐项比较修改前后的值。 安装 README 中的依赖后，从本目录运行最小示例。

    python -B scripts/deck.py plan examples/plan.json

输入为实际研究材料、模板和页计划。此命令仅检查计划。按 README 继续用真实模板和必要的原稿运行，输出可编辑 PPTX、证据映射、备注和渲染检查。

## 好效果

四页样例仅改末页标题和备注，前面三页的盘点结果保持一致。取消授权页后同一修改被拒绝。 这是本地合成数据上的功能测试。尚无与平台基础 Agent 的同案对照，正式分数和对照结果由平台评测。结构验证通过后仍需回读原文与成品。


## 本轮新增复核

指定原稿页及对象后，比较修改前后所有未授权的形状和运行文本，报告误改。交付逐页排练稿 rehearsal.md，并复读 PDF 正文和表格。


## 本题执行入口 · V4

对真实原稿运行 inspect，精确定位到页、形状和 run。原生图表、工作簿和媒体必须保持可复读。随稿检查 rollback.json 中的逆向文本修改和 before.json 原始讲稿。若任务要求改图表数据，另走原生图表编辑流程并重核工作簿，不能把仅改文字当作完成。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/deck.py plan examples/advanced.json

先用 plan 验证，再用 run 实际生成并用 preview 渲染。可编辑图表需要 openpyxl 和 python-pptx 1.0.2。chart 对象的 idx 为内容槽，file 为 UTF-8 CSV，首列类别，其他列名以空格及括号内单位结尾，kind 取 column 或 line。sha256 和 locator 指向实际源表，原稿已有图表的名称须对应 locator。重新打开时比较工作簿、类别和缓存值。只接受有更换授权的模板与底稿。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/07-slide-edit)
