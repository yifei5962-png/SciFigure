# 科研示意图生成与编辑

## 好任务

当一条边改向后，读者需要知道受影响的节点、证据和未改对象。

## 好作品

根据原始材料构建可追踪的节点和边，局部修订后用来源行和旧版模型复核对象。 安装 README 中的依赖后，从本目录运行最小示例。

    python -B scripts/figure.py examples/network.json out

输入为真实材料、来源定位和图稿约束，输出可编辑矢量图、渲染及证据映射。已有底稿按指定对象局部修订。

## 好效果

八种箭头写法、反向关系、版本差异及源数据改动均纳入回归。 这是本地合成数据上的功能测试。尚无与平台基础 Agent 的同案对照，正式分数和对照结果由平台评测。结构验证通过后仍需回读原文与成品。


## 本轮新增复核

对最终 SVG 独立复读每条折线顶点、箭头三角形和抑制横杠，逐点与模型路由复算坐标比较。若几何偏离，定位到边 ID，回到底稿修正并重新导出。复杂变换须展开后另行比对。


## 本题执行入口 · V4

先辨认原图的空间含义和箭头端点，列出固定位置、层级和不得改动的对象。逐个对照原文，再以不同缩放比例检查端点落点。编辑后比较锁定区域和源文件差异。

先读 task.md 和真实案例。S 为安装目录，通常是 /skills/weekly-skill。执行 python -B "$S/scripts/intake.py" /input /app/work/inventory.json，逐个核对原件散列、资源、输出合同与异常。随后在工作区建立本次输入。示例命令从技能根目录运行，正式执行必须替换成真实文件及可写路径。

    python -B scripts/figure.py examples/network.json out

涉及原稿修订时优先保留原稿。对具有唯一 ID 的纯矢量 SVG，先运行 python -B scripts/local_edit.py input.svg patch.json fresh。参照 examples/revision.json 指定原始值和允许变化的归一化矩形。脚本只在新目录输出，复核 diff.json、difference.png、figure.svg、figure.pdf 和 figure.png。使用 PyMuPDF、Pillow，优先调用 Inkscape，也可使用 CairoSVG。渲染器间字体或 CSS 有差异时必须重新核对。复杂混排、链接素材和不受支持的格式转用原生工具，保留原稿和完整差异。

若某项工具不兼容，保留已验证的原生文件与来源，定位失败步骤并换用可用工具完成。最后逐字段核对 result.json，记录真实变更和未决问题。

[本题公开源码及版本说明](https://github.com/yifei5962-png/SciFigure/tree/main/v4/01-schematic)
