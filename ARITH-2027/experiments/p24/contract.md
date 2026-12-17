# P24　独立归约三个完整 K 内积

按 [Xue 等 v5 的 §4.5 式 (16)](https://arxiv.org/html/2507.23387v5) 的三条归约流在 910B3 上重新实现，沿用本工程的打包、分块、累加器和实机编译器。没有复现 910A 的二进制或推定其逐位舍入。H=RN16(X)，L=RN16(s·(X−H))。分别计算 U=HH、V=LH、R=HL。每一路单独沿完整 K 归约，s∈{1,2048,4096}。默认 U+(V/s+R/s)；另测 (U+V/s)+R/s。可选对 A、B 以 P2 的 ar_range、ar_factor 先保护，再在合并后恢复。

## 生命周期

与 P19 相同的 SSH 环境、CANN 8.2.RC1、C220、ACL 1、单流、单批，物理 7 空闲门控。只在 P24 库激活 PlanV2(version=3,alg=7,pa=24,protect∈{0,1})。pb=0 先加交叉项，pb=1 先加主项。BM×BN=256×128 或 128×256，M、N 分别整除对应边长。沿用 ar_pack 低面、高面顺序，layout=4，chunk=4096，D=depth/2，D∈{64,128,256}，K/D 是不小于 S−1 的整数，S=2 或 4，S·D≤512，style=5 预取 S−1 级。正式 20 AIC 与 40 AIV，测试 G=1、3、7、20。可选因子表只读 4096 B，先由本流填好，保护模式 1 下 pa、pb 由 ar_factor 的实测最大值覆盖。

* 完整工作区 group=w∈[1,31]。依次发射 ar_cube(L,H)、ar_cube(H,L)、ar_cube(H,H)，每次独立 L0C 初始化并输出一个完整 FP32 ND 数组，最后一个占用 C。ar_sum3 按 4096 元素一段跨 2G 个 AIV 交错分配，读取这三段后原位覆盖 C 的对应段。三个乘法和合并之间由同流顺序保证可见性。scope=4 只导出三个平面供独立 CPU 合并验算。scope=2 只打包。scope 0、1、3 分别表示设备全程、预编码含尾部、主机全程。
* 有界环 group=32J+w，J=2、3 或 4。ar_terms 混合 1:2 单次一代。第 t 个输出 tile 由 g=t mod G 对应 AIC 和两个 AIV 负责，坐标由 P2 的 w 和 sw 计算。j=floor(t/G) mod J。GM 以 [g,j,3,BM,BN] 排列，面 0、1、2 为 V、R、U，各占 128 KiB，连续且对齐。总容量 G·J·384 KiB，20 核 3 槽时 22.5 MiB。在首次检查时两端各有 1024 B 哨兵。没有组间依赖。两名 AIV 分别读写各面上、下各 BM/2 行，经连续 4096 FP32 元素条带做向量合并，以 N 为行间距写回最终 C，输出互斥。
* StreamGemm 的 A/B 各 256 KiB L1，L0A、L0B 各两槽各 32 KiB，L0C 一槽 128 KiB。三次 piped 均以 K 为归约长度，最后几轮跨面或跨块预取。MTE1_MTE2、MTE2_MTE1 保护 L1，M_MTE1、MTE1_M 保护 L0AB，FIX_M 保护 L0C。每面首次 MMAD 初始化，末次 unitFlag=3 后 Fixpipe。AIC 在复用槽前等 DONE(8+j)，第三次 Fixpipe 后沿 PIPE_FIX 以 mode 2 发 READY(3+j)。AIV 在对应 READY 后读 GM，MTE3 完成后沿 PIPE_MTE3 回 DONE(8+j)。每次复用需两名 AIV 都完成。AIC 收齐末尾未消费的 DONE 后返回。空组无收发。
* 两种尾部各 3 条双缓冲 VECIN 和 1 条双缓冲 VECOUT，共 128 KiB UB，队列管理跨流水，PIPE_V 保护依赖。trace=buf[5] 仅用于诊断，按 P19 的 60×128 B 各端点隔离，末字段版本号 24。预打包使用同一 pack 在计时区间外完成。P19/P2 对照保留自身的临时区身份，不改变已归档库。
