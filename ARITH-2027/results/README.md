# 实验数据索引

本目录从 2026 年 12 月的实机研究归档中选取论文、报告和作图所需的汇总表与重放配置。运行 [check_checkout.py](../check_checkout.py) 可从这里的汇总值复核表 1。

| 问题 | 数据 |
| --- | --- |
| 主表的来源 | [表 1](paper_table.csv) · [ACL Event 统计](performance.csv) · [三个种子的全矩阵误差](all_full_reference.csv) · [全量汇总](all_full_summary.csv) |
| 尺寸、系数和输入分布 | [尺寸曲线](curve.csv) · [系数扫描](coefficients.csv) · [压力测试](stress.csv) · [复用试验](reuse.csv) |
| 长时间运行与瓶颈 | [连续运行](continuous_summary.csv) · [队列窗口汇总](queued_summary.csv) · [性能计数器](profile_summary.csv) |
| 证明和独立核查 | [理论分析](theory) · [Lean 核查记录](theory/lean/verification.json) · [整数点积样例](../tests/witnesses/README.md) |

## 统计约定

- `performance.csv` 的时间单位为微秒，`paper_table.csv` 为毫秒。表 1 使用 `condition=device`、`m=n=k=8192`、`batch=1`、`share=0`。若分析预编码、主机端耗时或连续负载，请先区分计时条件。
- `all_full_reference.csv` 的 `reference=full` 对应原生 FP32 输入的 FP64 参考，`reference=half` 对应先舍入至 FP16 的输入。`rf` 为相对 Frobenius 误差。表 1 使用前者，逐元素超差以 `fail4_count` 求和后除以元素总数。
- 主试验的 `fp`、`cast`、`rot`、`three` 分别代表原生 FP32、单项 FP16、rot128 和三项补偿。其他方法与指标见[研究报告](../report/research_report.md)。

## 数据边界

`formal/` 以及 `cohort/`、`p23/`、`p24/`、`p25/` 下的设备运行清单只保留配置、维度、种子、输入与可用输出指纹等重放信息。它们和顶层 [formal/](../formal) 中的 Lean 工程用途不同。部分负载表和进程汇总表移除了进程号、监测路径等字段，`load_points.csv` 仅保留图 15 使用的设备观测与列。

归档保留了生成 35 组图、离线查询页和检查论文主表所需的派生数据。个别 CSV 超过 GitHub 在线预览大小时，可下载后读取。逐事件时序、完整排队窗口、原始计数器文件和被剔除的试验保存在本地。涉及这些数据或预编译库的历史流程，包括 `paper_numbers.py`、`aggregate.py` 和 `validate.py`，需要完整实验归档。当前仓库可以检查汇总值的一致性和重放新实验，无法从头恢复原始时间序列。
