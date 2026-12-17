# The Accuracy Limit of Two Low-Precision Products for Matrix Multiplication

**IEEE ARITH 2027 匿名投稿稿件**　[8 页 PDF](ARITH2027_anonymous.pdf) · [LaTeX 源码](paper/paper.tex) · [中文研究报告](report/research_report.md) · [实验代码](src) · [Lean 证明](formal/README.md)

两个低精度乘积能在多大程度上逼近一个高精度乘积？这项研究先给出标量编码的误差界，再用 Ascend 910B3 上的独立矩阵乘法测量编码、归约和数值范围的影响。所有主要方案都从原生 FP32 矩阵出发，输出 FP32。

## 主要结果

在 8192 阶标准正态输入上，**rot128 含编码的设备耗时为 10.278 ms，相对最快的原生 FP32 基线加速 1.610 倍**。其相对 Frobenius 误差约为 FP32 的 6.59 倍。若逐元素精度要求更高，可对照三项补偿和缩放三项方案。

| 方法 | 设备耗时中位数 | 相对 FP32 加速比 | 相对 Frobenius 误差 | 逐元素超差比例 |
| --- | ---: | ---: | ---: | ---: |
| 原生 FP32，关闭 HF32 | 16.551 ms | 1.000× | 8.104 × 10⁻⁷ | 0.27% |
| 单项 FP16 | 5.349 ms | 3.094× | 2.937 × 10⁻⁴ | 79.10% |
| rot128 双乘 | 10.278 ms | 1.610× | 5.342 × 10⁻⁶ | 3.37% |
| 三项补偿 | 13.831 ms | 1.197× | 7.043 × 10⁻⁷ | 0.24% |
| 缩放三项 | 16.319 ms | 1.014× | 4.133 × 10⁻⁷ | 0.14% |

数据来自[论文表 1 的全部十种方案](results/paper_table.csv)。输入与输出常驻设备，时间包含所需编码和布局转换，不含主机传输。每种方法由 3 个进程分别预热 10 次、随机交错采样 41 次。另一次[连续运行试验](results/continuous_summary.csv)每窗口调用 492 次，rot128 和 FP32 的中位数分别为 10.638 ms 和 16.813 ms，加速 1.580 倍。

误差参考为原生输入的 FP64 矩阵乘积。三个种子 `3102401`、`3102417`、`3102429` 各检查 67,108,864 个元素，表中相对 Frobenius 误差取三个种子的中位数。逐元素超差比例在全部 201,326,592 个元素上统计，阈值为 $10^{-6}+10^{-4}|C_{\mathrm{ref},ij}|$。其他规模的抽样范围见[精度表](report/accuracy_tables.md)。

![不同方阵规模下的设备加速比](figures/02_speedup.png)

## 双乘算法与适用范围

对左右输入分别执行同一编码。取 $a=127/128$、$b=\sqrt{255}/128$，用 RN16 表示舍入到最近的 FP16 数。

$$
P_X=\operatorname{RN16}(a X), \qquad
Q_X=\operatorname{RN16}\left(\frac{X-a\,\operatorname{FP32}(P_X)}{b}\right).
$$

残差中的第二个 $a$ 参与一阶误差抵消。编码中的乘法和减法使用 FP32，两个 FP16 乘积 $Q_AQ_B$ 和 $P_AP_B$ 共享 FP32 累加器。实现可从 [AIV 编码](src/repack.hpp)、[AIC 乘加](src/stream.hpp) 和 [主机调度](src/host_v2.inc) 读起。

论文在两侧独立确定性编码、固定有符号权重、两乘积精确加权求和的模型下研究 $[1,2]$ 上的最坏绝对误差。当 $u\le 2^{-11}$ 时，最小最大误差在 $(17/16)u^{3/2}$ 与 $12u^{3/2}$ 之间。达到该阶的旋转角随精度变化。固定 rot128 的渐近最坏误差为 $\Theta(u)$。实际 GEMM 还受到消去、溢出和累加顺序影响，无法据此保证逐元素 FP32 精度。详见[证明复核](report/formal_review.md)和[原命题审计](report/theory_audit.md)。

## 如何查阅

| 目的 | 入口 |
| --- | --- |
| 阅读论文或修改源稿 | [PDF](ARITH2027_anonymous.pdf) · [正文和附图](paper) · [编译说明](paper/README.md) |
| 查看规模、精度与性能 | [研究报告](report/research_report.md) · [耗时表](report/performance_tables.md) · [误差表](report/accuracy_tables.md) · [全部 35 组图](figures) |
| 按门槛筛选结果 | 下载 [explore.html](report/explore.html) 后在本地浏览器打开，可离线使用 |
| 跟踪对照实验和迭代 | [P0 核对表](report/p0_checklist.md) · [逐轮记录](notes/iterations.md) · [增量实验](experiments) |
| 修改设备内核或测试程序 | [构建入口](CMakeLists.txt) · [内核](src) · [脚本](scripts) · [重放入口](scripts/replay.sh) |
| 复核理论和数值结果 | [Lean 工程](formal/README.md) · [汇总数据说明](results/README.md) · [整数点积核查](tests/witnesses/README.md) |

## 离线复核

在 `ARITH-2027/` 下执行。第一条命令只需要 Python 3 标准库，用于校验投稿 PDF 的摘要、输入指纹、表 1 的十行数字与 LaTeX 排版值，以及 35 组图表是否配对。

```sh
python check_checkout.py
```

用 Python 3.12 和 [requirements.txt](requirements.txt) 中的依赖做进一步核查。第二条命令会重建 27 对合成输入并核对哈希，第三条用精确整数点积核对三个种子的每组 1,024 个抽样位置和另存的最大误差位置。后者需要数 GiB 主机内存，覆盖范围限于选定位置。

```sh
python -m pip install -r requirements.txt
python scripts/portable_normal.py check
python tests/witnesses/check.py check
```

复绘和交互页面重建会写入 `figures/` 与 `report/explore.html`，建议在副本中运行。

```sh
python scripts/plots.py
python scripts/plots_ext.py
python scripts/plots_finish.py
python scripts/plots_more.py
python notes/explorer.py
```

论文使用 pdfLaTeX 和 IEEEtran。下列命令在 `paper/` 中生成 `paper.pdf`，保留目录上层的匿名投稿原件。

```sh
cd paper
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error paper.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error paper.tex
```

证明使用 Lean 4.24.0 和指定版本的 Mathlib。依赖版本、构建命令与各定理的证明文件见 [formal/README.md](formal/README.md)。

## 在 Ascend 910B3 上重放

实验环境为 Linux AArch64、CANN 8.2.RC1、毕昇 clang 15.0.5、CMake、Python 3.9.2、NumPy 1.26.4。板端使用 CANN 的 Python 环境。先核对 [env.sh](scripts/env.sh) 的安装路径。以下命令从 `ARITH-2027/` 执行，示例设备号沿用原实验，其他机器请按 `npu-smi info -m` 的映射设置并选择空闲卡。

```sh
bash scripts/replay.sh init
npu-smi info -m
export LAB_PHYSICAL=7 MPG_DEVICE=1
bash scripts/replay.sh smoke 1
bash scripts/replay.sh verify 1
bash scripts/replay.sh bench 1
```

- `init` 只创建独立工作目录。其余模式在新的 `FRESH` 目录中编译运行，默认位置为 `tmp/`，可通过 `REPLAY_ROOT` 调整。末尾数字 1、2、3 选择对应种子。
- `smoke` 在 512 阶矩阵上核对完整哈希和 FP64 参考。`verify` 增加 8192 阶全矩阵哈希与 256 × 256、完整 K 的参考抽检。`bench` 再采集交错 ACL Event 计时。
- `bash scripts/replay.sh reference 1` 重算该种子的 8192 阶全量参考，每组至少预留 18 GiB 临时磁盘和足够的主机内存。`profile` 模式另需 `msprof op`。
- 自有输入可调用 `bash scripts/replay.sh apply rot A.npy B.npy C.npy`。A 和 B 应为内维相同的二维 FP32 数组，C 为新文件。该入口的总耗时还包括编译和文件读写。

## 归档范围

本目录保留稿件、独立 GEMM 源码、实验脚本、证明、报告、汇总表和合成测试样例。逐次计时、原始 profiling 目录、真实 Cholesky 面板、旧版构建快照、预编译库和投稿回执留在本地。阅读原报告时，标有“本地归档”的证据及依赖完整历史记录的审计脚本需使用原始工程。详见[数据范围与复核限制](results/README.md)。
