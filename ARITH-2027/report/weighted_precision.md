# 加权共同编码的三个误差阶

[回到总报告](research_report.md) ｜ [主定理](formal_review.md) ｜ [Lean 工程](../formal/README.md) ｜ [可执行检查](../scripts/weight_net.py)

## 要解决的问题

对固定的两路解码权重，是否只需把编码器设计得足够好，就可以达到双乘一般模型的极限？固定有理权重、固定无理权重和随精度选择的有理权重给出了三个不同答案。以下结论限制了锚点的码字，允许锚点之外取任意共同编码，包括不连续、依赖精度和不服从最近舍入的编码。证明对全区间成立，部分结论还覆盖离散输入。所用权重、两项解码和乘积均为实数精确运算。

## 1　定义与双边估计

单位舍入误差 $u=2^{-t}\le 1/2048$。通道数为零和全部具有至多 $t$ 个有效二进制位的有符号浮点数，指数无界。取 $0<d\le1/2$，$1\in X\subset[1,2]$，用同一对函数 $P,Q$ 将左右输入编码成通道数，并满足 $P(1)=Q(1)=1$。定义

$$
K_d(x,y)=(1-d)P(x)P(y)+dQ(x)Q(y),\qquad
\varepsilon_d(X)=\inf_{P,Q}\sup_{x,y\in X}|K_d(x,y)-xy|.
$$

还可以要求所有 $x\in X$ 中已是通道数的点都满足 $P(x)=Q(x)=x$。以下同一个估计分别适用于有、无这一附加要求的两种下确界。若进一步取消锚点归一化，下面的固定权重下界未必适用。特别是将旋转码形式上除以一个常数可能使其失去浮点可表示性。

令 $N\ge0$ 为实数，$\delta_d(N)$ 为圆周上整数倍 $kd\bmod1$ 的覆盖半径，即

$$
\delta_d(N)=\sup_{t'\in\mathbb R}\min_{\substack{j,k\in\mathbb Z\\ |k|\le N}}
 |t'-j-dk|,\qquad
\Phi_d(u)=\inf_{N\ge0}\left\{u\delta_d(N)+du^2N^2\right\}.
$$

计入跨越 0 的间隙，覆盖半径等于相邻不同余数之间最大间隙的一半。$N$ 只需取非负整数，因为半径在相邻整数之间不变，二次代价递增。$X$ 若在 $[1,1+u]$ 上的填充半径不超过 $\rho\le u/32$，则

$$
\boxed{\quad(\Phi_d(u)-\rho)/8\le\varepsilon_d(X)\le17\Phi_d(u).\quad}
$$

填充半径的意思是对小区间中每个实数都能在 X 内找到距离不超过 $\rho$ 的点。允许这些近邻落到小区间之外。$X=[1,2]$ 时取 $\rho=0$。Lean 的 [Weight.sandwich](../formal/Rotation/WeightBound.lean) 对可行的一致误差上界取下确界，避免对无界函数套用极值存在性。有限的可行上界总能由简单的共同舍入得到。

## 2　为什么任何编码都受余数间隙限制

记 $e$ 是任一可行上界，$L=(1-d)P+dQ$。若 $e\ge u/16$，取 $N=0$ 即有 $\Phi_d\le u/2\le8e$。以下设 $e<u/16$。对小区间内任一点选取 X 中近邻 x，则 $1\le x\le1+u+\rho\le21/20$。检验 $(1,x)$ 和 $(x,x)$ 分别给出

$$
|L(x)-x|\le e,\qquad
(1-d)(P(x)-x)^2+d(Q(x)-x)^2
 = K_d(x,x)-x^2-2x(L(x)-x)\le 3.1e .
$$

左端也等于 $(L(x)-x)^2+d(1-d)(Q(x)-P(x))^2$。故 $d(Q-P)^2\le6.2e$。

**小权重需要先处理。** 若 $d<u$，对 $1+u$ 的近邻有 $|L-P|\le\sqrt{6.2de}\le3u/4$。由三角不等式，$P$ 到 $1+u$ 的距离不超过 $\rho+e+3u/4<u$。但 $1+u$ 是相邻通道数 1 和 $1+2u$ 的中点，得到矛盾。因此小误差必有 $d\ge u$。

**格点和覆盖。** 现在两个权重都至少为 u，由 $3.1e<u/4$ 得两码均大于 $1/2$，因而都在 $u\mathbb Z$ 上。取

$$
N=\sqrt{\frac{6.2e}{du^2}},\qquad k=\frac{Q-P}{u}\in\mathbb Z,\qquad |k|\le N .
$$

对任意 $t'$，用 $1+u\{t'\}$ 的近邻 x，$L(x)/u=P(x)/u+dk$，而 $1/u$ 为整数。故 $\delta_d(N)\le(e+\rho)/u$，从而 $\Phi_d\le 7.2e+\rho\le8e+\rho$。没有假定最佳编码器能取到下确界。见 [Weight.lower](../formal/Rotation/WeightLower.lean)。

## 3　由覆盖构造浮点码

对任一 N，置 $\delta=\delta_d(N)$，$C=u\delta+du^2N^2$。若 $C\ge u/4$，让两码都等于 x 最近的通道数，坐标误差至多 u，乘积误差至多 $4u+u^2\le17C$。以下设 $C<u/4$。

用覆盖检验 $1/2$ 得 $1/2\le\delta+dN$，配方得

$$
C\ge u/2-d/4+d(uN-1/2)^2.
$$

故 $d>u$。由 $du^2N^2<u/4$ 得 $uN<1/2$，且 $4u\delta<u$。对每个 x，选整数 $j,k$ 使 $|k|\le N$ 且 $|j+dk-x/(4u)|\le\delta$，取

$$
P=4uj,\qquad Q=4u(j+k).
$$

于是 $|L-x|\le4u\delta,\ |Q-P|\le4uN<2$。两码绝对值均不超过 $2+u+2(1-d)<4$。这一步保证 $4u$ 的整数倍确实可被通道表示。若 x 本来已是通道数，直接取 $P=Q=x$，上述两条不等式仍然成立，锚点亦满足。最后利用

$$
K_d(x,y)=L(x)L(y)+d(1-d)(Q(x)-P(x))(Q(y)-P(y))
$$

得误差上界 $(2+2+1/4)4u\delta+16du^2N^2\le17C$。对 N 取下确界完成构造。见 [Weight.pair_code](../formal/Rotation/WeightUpper.lean) 和 [Weight.upper](../formal/Rotation/WeightBound.lean)。

## 4　全区间上的三组推论

以下均取 $X=[1,2]$。因 $1\le xy\le4$，相对误差只需将绝对误差下界除以四即可得到同阶结论。

|权重 d|绝对误差下界|绝对误差上界|条件|
|---|---:|---:|---|
|固定 $p/q$|$u/(16q)$|$17u/2$|固定正分母，$0<p/q\le1/2$|
|$\sqrt 2-1$|$u^{4/3}/64$|$170u^{4/3}$|指定实数权重|
|$1/q$|$u^{3/2}/32$|$17u^{3/2}$|整数 $q\ge2$，$1\le q\sqrt u\le2$|

**固定有理数。** 在单位圆上所有余数均为 $1/q$ 的整数倍。检验 $1/(2q)$ 得 $\delta_d(N)\ge1/(2q)$，上界取 $N=0$。若 q 随精度增大，该下界的常数同时变化，不能推出固定的一阶阻碍。

**二次无理数。** 令 $B=u^{-1/3}\ge1$。用 $2\lfloor N\rfloor+2$ 个均匀目标点检验至多 $2\lfloor N\rfloor+1$ 个余数，得 $\delta_d(N)\ge1/(4N+4)$。若 $N\le B$，代价至少 $u/(8B)$。若 $N>B$，二次代价即超过 $u/(8B)$，因为 $d\ge1/8$。反向用整数递推 $(p,q)=(0,1)\mapsto(q,2q+p)$，保持 $|p^2+2pq-q^2|=1$。首次越过 B 时有 $B<q\le4B$，并有 $\gcd(p,q)=1$。利用 $d^2+2d=1$ 因式分解得 $|qd-p|\le1/q$。每个 $1/q$ 格点可由某个 $kp/q$ 模 1 表示，$|k|\le q$。把 $p/q$ 换回 d 至多再移动 $1/q$，于是 $\delta_d(q)\le3/(2q)$。代价至多 $10u/B$。这里证明的是这一种无理权重，未将结论推广给所有无理数或有限位近似值。

**可变有理数。** 取 $N=q/2$，所有 $1/q$ 格点均可由最小绝对值代表元达到。于是 $C=u/(2q)+u^2q/4\le u\sqrt u$，反向用上述有理下界。对最后一行，一般双乘下界另给出更强的常数 $17/16$。具体见 [WeightCount](../formal/Rotation/WeightCount.lean)、[Pell](../formal/Rotation/Pell.lean)、[Regimes](../formal/Rotation/Regimes.lean)、[WeightScale](../formal/Rotation/WeightScale.lean)。

## 5　从存在性到可实现的 Wq

令 $H=\mathrm{RN}_u(x)$，$T_* = H+q(x-H)$，$T=\mathrm{RN}_u(T_*)$，$d=1/q$。取 $P=H,Q=T$。在精确计算 $T_*$、无范围异常的条件下，写 $H=x+\Delta,\ T=T_*+\eta$。则

$$
K_{1/q}(x,y)-xy=(q-1)\Delta_x\Delta_y+
  (T_{*x}\eta_y+\eta_x T_{*y}+\eta_x\eta_y)/q.
$$

因为 $|T_*|\le (1+(q-1)u)|x|$，其相对误差上界和取 $\lambda=q$ 的旋转方案相同。$q\asymp u^{-1/2}$ 时，Wq 因而也是可实现的理想编码上界例子。对原本为通道数的输入，两码都等于输入，数学解码保留所有这些乘积。对实际设备必须再考虑 $T_*$ 的计算舍入、通道溢出、分离累加和 FP32 合并。

设 $M=H_AH_B,\ U=T_AT_B$。直接计算 $((q-1)M+U)/q$ 和差分计算 $M+(U-M)/q$ 的精确结果相同。后者在 $M=U$ 均为有限 FP32 时保持其数值，包括用舍入倒数相乘的情况，两者的零符号可能不同。若 M 与 U 异号且接近最大值，差分也可能溢出，不能据此断言普遍优于直接合并。示例和具体运行顺序见 [P23 契约](../experiments/p23/contract.md)。

## 6　独立可计算检查

[weight_net.py](../scripts/weight_net.py) 用整数对表示 $\mathbb Z[\sqrt 2]$ 的元素，以整数比较和平方根取整计算次序。逐个插入两个新余数，维护圆周最大间隙。当二次惩罚已不小于历史最佳值，所有后继均可排除。有理权重还可在所有余数出现后结束。$1/q$ 的最大间隙为 $\max(1,q-2N)/q$，此时 N 取整数，直接检查分段二次函数的最小值。7 类权重、$t=11,\ldots,33$ 共 [161 行数表](../results/theory/weight_net.csv)，同时保存整数形式与仅供查看的十进制数。

$t=11$ 时，$d=1/64$ 的最小代价出现在 $N=32$，$\Phi=2^{-17}$，$d=\sqrt 2-1$ 时最优 $N=8$，$\Phi\approx2.36709\times10^{-5}$。[构造抽查](../results/theory/weight_stress.csv)对每类选择 260 点的全部有序对，合计 473,200 对。抽查检查了码字合法性、插值与上界，不能用观察到的最坏值替代定理中的下确界。也不能将 $\Phi$ 当成某个 GEMM 的实测误差。

**容易误判之处。** 固定 W64 和随精度取 $q=2^{\lceil t/2\rceil}$ 在 binary16 完全一致，却属于两种不同的渐近族。类似地，在一个位宽上找到最佳常数，不能单凭这一点识别渐近指数。
