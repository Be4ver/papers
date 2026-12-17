# P8　按 K 面板交接及缓存提示

在独立 P8 库上保留 P2 普通内核和 P5、P7 对照。沿用 P7 的 CANN 8.2.RC1、C220、MIX 1:2 拓扑、mode 2 语义和可见性约束。只在 protect=0、alg 取 0、1、2 时解释 pa 的三个低位，分别要求 C、A、B 在 GlobalTensor 调用 SetL2CacheHint(CACHE_MODE_DISABLE)。对应本机 basic_api/impl/kernel_tensor_impl.h 和官方[接口说明](https://www.hiascend.com/doc_center/source/zh/CANNCommunityEdition/82RC1alpha001/API/ascendcopapi/atlasascendc_api_07_00033.html)。这是逐张量的缓存提示，生效程度由实测判断。FP32 和原生半精度也接受同样提示。pa=0 保留普通策略。保护路径完全绕过此扩展。

仅 pb 大于零时选择 ar_panel，限制 batch>1、share=0、scope=0、M=N=128、K 为 D 的整数倍、alg 为 1 或 2、layout 为 1 或 4。S=pb∈{2,3,4} 是配对 GM 环的槽数。L=depth=alg×D。G=1、3、7 或 20。每个配对组含一个 AIC 和两个 AIV，所有组仅使用不相交的 GM 位置。批数乘 K/D 必须不小于 GS，缩减核数测试仍按上界分配。

组 g 的本地代次 e 读批号 g+floor(e/(K/D))G 中第 e mod (K/D) 个面板。一侧文件内容为 128D 个 FP32，原始 A 跨行步长 K，B 跨行步长 128。两个 AIV 负责相同批次的分片，group−1 的低位为 1 时改成每个 AIV 独占一个操作数。GM 两侧均为 [S,G,128L] 半精度，槽 j=e mod S。写成连续 ND 内块，或与 P2 相同的块内 NZ。AIV 覆盖循环槽前等待该槽前一个代次的 DONE。首 S 段免等。两者经 PIPE_MTE3 发布 mode 2 READY(3+j)。AIC 消费后按双侧完整块读入 L1，最后一条读的 PIPE_MTE2 后发布 mode 2 DONE(8+j)。之后 GM 允许覆盖，L1、L0 事件仍然各自保护本地生命周期。group−1 的次低位决定当前面板立刻发射，或预取下一面板后再发射。所有局部计算按 e 递增进行，第一条 MMAD 初始置零、末条 unitFlag=3，每 128×128 个 FP32 输出只写一次。AIV 出口回收本组最后 S 个代次的 DONE。配对组独立完成，不假设跨组对齐。
