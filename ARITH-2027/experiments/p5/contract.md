# P5 小块批量流水

仅在独立 P5 库中启用。CANN 8.2.RC1，KERNEL_TYPE_MIX_AIC_1_2，每轮 G 个 AIC 与 2G 个 AIV。描述符沿用 P2 的 version=3，M=N=128、K∈{128,256,384,512}、原生 FP32 输入、输出、batch>1。alg=1 或 2，style=2，scope=0，group=64+s 表示全幅 GM 缓冲，group=128+s 表示双槽 GM 循环缓冲，s∈[1,32] 是每段每核领取的最多批数。每段最多 Gs 个任务，段号 i 对每个端点相同，最后一段按实际 batch 截断。20 核正式测量，1、3、7、20 核测试含尾段。

源为紧密 ND A[batch,128,K] 和 B[batch,K,128]，共享侧只含一个矩阵。编码目标为 P2 内部布局 [batch,128,E] 和 [batch,E,128] 或 P2 的块内 ND/NZ 形式，E 为 K 或 2K，首地址和所有批偏移均为 32 B 对齐。每个分量在计算内核中恰读一次输入，输出每批独占 128² 个 FP32，不回用。仅写本段对应的 GM 地址，全幅版偏移 iGs，循环版偏移 (i mod 2)Gs，仍以完整工作区上界申请，比较相同的调用成本。共享侧只在 i=0 写入且整个调用不覆盖。

|同步|发布与消费|复用|
|---|---|---|
|AIV 本地|P2 TQue 对 MTE2→Vector→MTE3，按行片双射写独占地址|写队列释放前已提交传输|
|全体写完|全部 2G 个 AIV 每轮用 mode 0、PIPE_MTE3 信号 2 同步，随后以 mode 2、PIPE_MTE3 给配对 AIC 发布 READY(3+i%2)|同号 READY 在 DONE 消费后才可重发|
|AIC 读完|每个 AIC 等 READY 后处理自己的局部批次，L1/L0A/L0B、L0C 采用 P2 独立本地事件。最后一条 MMAD 的 unitFlag=3 把结果交给 Fixpipe，随后由 PIPE_FIX 发布配对 DONE(8+i%2)|每个端点即便最后一段为空也按相同次序发送与等待|
|双槽释放|i≥2 时每个 AIV 在复用前先消费配对 AIC 的 DONE，再由全部 2G 个 AIV 在 mode 0、PIPE_MTE3 信号 1 等待全体释放。完成之前不提交覆盖前一段的 GM 写入|非循环版也采用相同规则，排除同步成本差异。出口排空最后两段的 DONE，不再写入|

跨核模式和交接由 P2 的 ar_overlap 与原工程 ar_fused 同类协议验证。一次 ACL 提交为一个完整 epoch 序列，GM 只能在该次提交结束后重用。
