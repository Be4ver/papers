# IEEE ARITH 2027 投稿前证据核对

更新于 2026-12-17。当前交付是研究内部稿，未经外部同行评审，未上传或提交。建议按英文长文准备。主线放在两个浮点乘积的最坏误差阶、构造、保存低精度原值所需的条件和可复核的硬件代价。

[论文 PDF](../ARITH2027_anonymous.pdf) · [英文摘要](../paper/abstract.txt) · [中文报告](research_report.md) · [形式化清单](../formal/README.md) · [主表数据](../results/paper_table.csv)

## 1　检验哪些主张

此前的首创性笔记在投稿时间表中列出了近期对照任务，没有给出单独编号的 P0 清单。这里按证明可信度、相同乘积预算、强三项基线、实机算术、实验公平性和可复现性解释 P0。以下实验均已完成。独立人类复核、作者授权和实际投稿另列。

|投稿风险|已完成的检查|证据和结论|
|---|---|---|
|把固定角当作最优阶|重新推导，检查零通道、负权、不连续编码、稀疏输入、区间上端和最终舍入。在 Lean 中验证显式常数，另用 SMT 复查部分不等式。|[初次审计](theory_audit.md) · [最终证明](formal_review.md) · [内核记录](../results/theory/lean/verification.json)。最小最大绝对误差界为 $[17/16,12]u^{3/2}$，固定 $127/128$ 最坏为 $\Theta(u)$。|
|把标量界当作矩阵输出保证|构造同码碰撞，测试填零的单项与双项，区分编码、归约、消去。|[同码反例](../results/theory/npu_witness.csv) · [累加反例](../results/probes/counterexamples.csv) · [分解](../results/full_decomposition.csv)。精确差为 $-2^{-18}$ 的点积实际返回零。|
|缺同成本基线|原生 FP32、普通单项、仅补 A、仅补 B、W64、rot128、λ=86，另有 Wq、WDq、不同左右编码和 15 MiB 环形合并。|[主表](../results/paper_table.csv) · [工作区](../results/workspace.csv) · [匹配分块压力](../results/tail_times.csv)。单侧更快但误差约大 39 倍。W64 在改进合并调度后与 rot128 的速度差距缩小。|
|三项对照过弱|面板 LH、HL、HH，完整 K 顺序，残差放大 4096、2048，设备扫描和恢复，三个独立 K 归约后一次合并，输出数组和环两种调度。|[全归约](../results/term_full_summary.csv) · [保护](../results/term_summary.csv)。32784→32768，放大后残差 65536。复现范围风险并计入保护代价。|
|混淆通道可表示性与乘积精度|逐字读回、正负零、最小次正规、舍入边界、全部 63,488² 有限位型组合的填零单乘积，普通 K 另查。|[有限对](../results/scalar_pairs.csv) · [加权合并](../results/weight_pairs.csv)。直算 W69 有 849,395,020 个数值失配，差分形式零失配。此处把两种零视为数值相同。|
|过拟合归约模型|实测 FTZ、尾位和分段归约。比较归约模型与强消去、极小扰动探针。|[向量](../results/probes/vector.csv) · [半精度](../results/probes/half.csv) · [对齐探针](../results/probes/extreme.csv)。16 项模型在窄分布上可吻合，却有可构造反例。|
|基线和参数选择偏向|每主方法、训练尺寸各 12 个计划，两种调用节奏。保留相同块形、不同 FP32 调度、原版、厂商及低有效位检查。性能与 PMU 按哈希对齐。|[选择器](../scripts/locked.py) · [冻结计划](../results/grid_8192_8192_8192_frozen.json) · [厂商](../results/vendor_precision.csv) · [校验](../scripts/validate.py)。保留失效路径供审计。|
|训练集与试验集混淆|1536、3584、5120 等尺寸另行调优，12288 与 16384 沿用 8192 方案，另对 8 个未选参尺寸按最近尺寸迁移，三个独立正式进程，另 15 个新种子和进程，第二张 910B3，长窗口。|[参数计划](../results/cohort/plan.json) · [整进程重采样](../results/cohort_summary.csv) · [无调优迁移](../results/square_summary.csv) · [跨卡](../results/transfer_times.csv) · [长窗口](../results/continuous_summary.csv)。1.610 的区间仅对该工作负载成立。|
|靠稀疏抽样得出全矩阵说法|主表各方法 8192 阶三种子完整 FP64 参考。检查最大误差整数比，强消去另用整数尾数。全面与抽样对照分列。|[主表全量](../results/all_full_reference.csv) · [最大误差](../results/worst_exact.csv) · [消去](../results/cancellation_ref.csv) · [扩展复核](../results/full_archive_check.json)。|
|只比较非等精度速度|M=N=1024，9 组分布、K 为 128、512、2048、8192，15 种方法，三种子都有限且误差达标才入选。|[逐例选择](../results/target_decisions.csv) · [汇总](../results/target_summary.csv)。相对 F 门槛 $10^{-5}$ 时 rot128 在 36 例中通过 20 例，11 例快于最快合格 FP32，门槛 $10^{-6}$ 时为 8 和 5。|
|主机和设备口径混用|同形状分列预编码、编码、完整设备和带 H2D/D2H 的主机延迟，保存重复使用与小批量。|[全量表](../results/performance.csv) · [复用](../results/reuse.csv) · [批量](../results/batch.csv)。主加速以完全相同条件下的最快有效 FP32 为分子。|
|外部复现困难|从干净目录重编四个库，复算 103 个完整大矩阵哈希，跨平台核对 27 对正态输入。|重编记录（本地归档） · [输入恢复](../scripts/portable_normal.py) · [运行说明](../README.md)。仅在原硬件及可用软件环境上验证，不能推断所有工具链逐位相同。|

**归档后验证**　再次从解压目录重编，独立重放 2,501 条事件、四组性能计数器和种子 3102417、3102429 全量误差表。对三种子各 1,024 个位置和 33 项极值记录以无界整数核对。两端[整数复算表](../tests/witnesses/evidence/summary.csv)逐字节一致。范围见[中文报告](research_report.md) §7.11–7.12，日志见候选包复核（本地归档）。

## 2　首创性审查与引文边界

**可以支持的判断。** 在本轮公开资料和已读正文中，尚未找到与本文相同的四个逐标量映射、两个固定带符号实权重、浮点分离约束、最坏输入、精确加权解码的匹配上下界证明。由此可以提出并证明一个具体定理。不能据此断言世界范围内没有同一结果。英文稿避免使用 first、unprecedented 或首次恢复 FP32 等主张。

- [Boufounos 与 Oppenheim 的作者稿第 5 页式 (14)–(15)](https://boufounos.com/Publications/Boufounos_Oppenheim_JASP05.pdf#page=5)已经有后一个系数扣除前一项误差投影的机制。对共线向量 $a,b$，取系数 $ax,bx$，修正后得到 $bx-(a/b)(P-ax)$。因此第二分量公式存在明确的相邻先例。本文研究两个独立编码的内积、精度阶与保持子域。
- [Markidis 等第 6 页式 (2)–(3)](https://arxiv.org/pdf/1803.04014#page=6)给出单侧修正和两字展开。[CANN 接口定义](https://gitcode.com/cann/ops-nn/blob/906bebbb46b0be523857bab52e9163b030329537/matmul/matmul_emu_split_weight/docs/aclnnMatmulEmuSplitWeight.md)和[注册源码第 19–22 行](https://gitcode.com/cann/ops-nn/blob/906bebbb46b0be523857bab52e9163b030329537/matmul/matmul_emu_split_weight/op_host/matmul_emu_split_weight_def.cpp)确认其双路 BF16 路径限制激活输入为 BF16，只拆权重。四个源文件已按固定提交核对摘要。[Fasi 等 C6 页](https://nhigham.com/wp-content/uploads/2023/02/fhlm23.pdf#page=6)关于删项的限制针对常规拆分，不能直接作为所有双乘编码的一阶下界。
- [Ootomo 与 Yokota](https://arxiv.org/abs/2203.03341)和 [Xue 等 v5 第 4.5 节与式 (16)](https://arxiv.org/html/2507.23387v5)提示需要区分残差放大、累加位置和按项完整归约。[Desrentes 等 ARITH 2025](https://www.arith2025.org/proceedings/215900a073.pdf)讨论专用多字点积算术。本项目报告的是本地实现的公式对照，不能写成对他人原内核的速度排名。
- [Ordentlich 与 Polyanskiy](https://people.lids.mit.edu/yp/homepage/data/2025_matmul_isit.pdf)研究比特预算下高斯矩阵的均方风险。[Gribonval 等](https://tmary.perso.lip6.fr/doc/rank1quant.pdf)为给定秩一目标选择缩放。[Sao 等](https://arxiv.org/html/2609.05641v1)研究加抖量化的均方误差。[Liu 式 (5)](https://arxiv.org/pdf/2612.21447#page=3)量化发生在形成乘积之后。审稿人可能质疑相似题名，应直接比较量词和解码位置。
- [检索批次](../notes/search.json)记录本轮新增的 21 个中英文检索式、返回链接与源码摘要。命中列表仅用于筛查。[证据日志](../notes/ledger.json)与[检查结果](../notes/ledger_check.txt)保留两个有意不采纳的主张。检查工具因普遍精度及速度被反例否定、全球首创性证据不足而列出 7 条审读提示。尚无订阅数据库的穷尽式全文排查、独立人类专家意见或任何专利法律判断。

## 3　投稿前仍由作者决定的事项

1. 请由熟悉数值分析的人独立检查下界中四点行列式恒等式、量词、离散填充距离与有限格式舍入推论。Lean 核验覆盖形式化命题，论文中的英文陈述、模型与硬件对应仍需要人审。作者还应检查真实面板的使用权限、团队分工、署名、利益冲突和软件公开范围。
2. [IEEE ARITH 2027 征稿页](https://www.arith34.org/cfp.html)列出的摘要截止为 **2027 年 1 月 16 日北京时间 23:59:59**，全文截止为 **1 月 23 日北京时间 23:59:59**。英文长文最多 8 页含参考文献，IEEE CS 会议格式，双盲，禁止同时送审其他会刊。投稿入口为 [EasyChair](https://easychair.org/conferences/?conf=arith2027)。投稿前再次查看官网更新。
3. 当前稿已匿名，保留 [IEEE 要求的生成内容披露](https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/)。作者应按实际最终文本核准披露，检查自引、文档属性和附录。完整研究包含设备记录、开发历史、真实面板及本机路径，只供内部审计。分离的匿名候选包不含这些材料，公开前仍需作者审核。未对外发送文件。
