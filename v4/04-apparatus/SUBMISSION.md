# 实验装置与技术路线图

## 好任务

实验装置的信号走向与操作先后常被混画，少标一个接口会使读者误解连接。

## 好作品

分列装置拓扑和方法顺序。为每件部件分配稳定编号，逐条列明起止端口、传递介质与方向。 安装 README 中的依赖后，从本目录运行最小示例。

    python -B scripts/compose.py examples/plan.json out

输入为真实材料、来源定位和图稿约束，输出可编辑矢量图、渲染及证据映射。已有底稿按指定对象局部修订。

## 好效果

光束及电压两段信号能从起点到达采集卡。改错探头输入介质会触发端口不兼容。 这是本地合成数据上的功能测试。尚无与平台基础 Agent 的同案对照，正式分数和对照结果由平台评测。结构验证通过后仍需回读原文与成品。


## 本轮新增复核

检验起点与终点全集、前向可达性和反馈是否闭合。查看 evidence.json 的 _terminal_paths 检查每个部件能到达哪些终点。核对 object-index.csv 中每个分支标签及来源。


## 本题执行入口 · V4

按来源先列装置、接口、位置、流向，再列操作编号及里程碑。相同部件须分配不同 ID。分流后逐支跟踪到终端，汇合处确认输入端口不冲突。实线光路、虚线电压、点线数据的默认值可由边的 stroke、style 覆盖。用图注写明比例、流型与省略部件。若要求实体结构图，保留原始器件位置与接口，拓扑图仅作辅助。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/compose.py examples/advanced.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

连续多行依据可在 source 指定首行，through 指定末行。改写后的标签使用 source_terms 记录原文词组，并在 mapping_reason 中写明依据。必须另核对原始 PDF，禁止自行拼接互不相关的原句。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/04-apparatus)
