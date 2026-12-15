# 学术汇报内容组织

## 好任务

时间有限的汇报容易在解释方法前堆满术语，结尾却没有时间说明局限。

## 好作品

先确定听众已有知识与要回答的问题，再给每页指定主张、时间、术语前置条件和下一页的过渡语。 安装 README 中的依赖后，从本目录运行最小示例。

    python -B scripts/deck.py plan examples/plan.json

输入为实际研究材料、模板和页计划。此命令仅检查计划。按 README 继续用真实模板和必要的原稿运行，输出可编辑 PPTX、证据映射、备注和渲染检查。

## 好效果

四页累积 90 秒并附讲稿。让第一页依赖尚未说明的概念会被拒绝。 这是本地合成数据上的功能测试。尚无与平台基础 Agent 的同案对照，正式分数和对照结果由平台评测。结构验证通过后仍需回读原文与成品。


## 本轮新增复核

按页输出带起止时间、主张、承接语和引文的 rehearsal.md。中文逐字、英文逐词估计讲述负荷，超时风险先缩写讲稿再复核。禁用未介绍术语。


## 本题执行入口 · V4

按听众拆分关键问题与回答，区分必讲结论和备用材料。brief.redistribute 开启后将 seconds 作为页面权重，保留 fixed_seconds，预留每页 pause，按讲稿长度将剩余时间分配到整秒。用 questions.json 逐页查问答和出处。不够时先压缩内容，不能擅自增加总时长。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/deck.py plan examples/advanced.json

先用 plan 验证，再用 run 实际生成并用 preview 渲染。可编辑图表需要 openpyxl 和 python-pptx 1.0.2。chart 对象的 idx 为内容槽，file 为 UTF-8 CSV，首列类别，其他列名以空格及括号内单位结尾，kind 取 column 或 line。sha256 和 locator 指向实际源表，原稿已有图表的名称须对应 locator。重新打开时比较工作簿、类别和缓存值。只接受有更换授权的模板与底稿。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/08-story)
