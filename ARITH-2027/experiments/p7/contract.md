# P7　每个 AIC 和两个 AIV 的局部批次流水

在独立 P7 库复用 P2 的 AIC 流水以及 P5 的全局屏障对照。芯片、CANN、编译、原生输入和维度协议见 P5。新增 ar_local，KERNEL_TYPE_MIX_AIC_1_2。AIV 逻辑号由 CANN 8.2.RC1 的 basic_api/impl/dav_c220/kernel_operator_common_impl.h 中 GetBlockIdxImpl 计算，等于 2 乘 AIC 序号加子块号。GetBlockNum 返回 G。模式 2 用 C220 的 NotifyEventImpl 与 WaitEventImpl，生产端在 PIPE_MTE3 完成后发布，配对消费者等待。C220 的 DataCopyUB2L1Impl 仍然经 GM 中转，本试验显式分配可复用 GM 缓冲，不假设存在跨核的 UB 指针。

输入是标准 ND FP32，输出是每批独立的 128×128 FP32。每轮 1、3、7 或 20 个 AIC 与其 2G 个 AIV 参加。描述符 group=161+(W−1)+8(S−2)+32V，1≤W≤8，2≤S≤4，V 为 0 或 1。sw 为 0 时由 FIX 确认，1 时由 MTE2 确认 GM 读完。style=3 表示共享侧在 L1 全 K 常驻，其他情况取 2。每批对应连续对齐的 128K 个 FP32 输入、128E 个编码半精度数，E 为 K 或 2K。scope 仅取 0。共享侧只占一批。非共享侧保留全幅分配的上界，实际只寻址 min(batch,GSW) 批。

若存在共享侧，2G 个 AIV 先合作仅编码一遍，所有写入经 mode 0 的 MTE3 标志 2 完成，再进入本地流水。共享侧在调用结束前只读。无任务的端点也参加这道屏障。之后各组只处理批序号模 G 等于本组 g 的任务。局部第 i 段从 g+iWG 开始，每次加 G，最多 W 批，尾段截断。GM 槽号 j=i mod S，对应基地址 g+jWG，输入写入者只属于本组。V=0 或有共享时，两 AIV 分担每一侧的不相交行片。V=1 且不共享时，两个 AIV 分别独占左右侧。

每组从空槽开始。段 i 在覆盖同槽前消费 DONE(8+j)，首 S 段除外。两 AIV 写完后以 mode 2、PIPE_MTE3 发 READY(3+j)。AIC 等待配对 READY 后读完整段，最后用 mode 2、PIPE_FIX 或 PIPE_MTE2 发 DONE。早释放只允许覆盖已完全读入 L1 的 GM 位置，不放弃 L1、L0A、L0B、L0C 的生命周期约束。L1 由 MTE1 释放，L0 输入由 MMAD 释放，L0C 由 Fixpipe 释放。尾段无额外预取。每个 AIV 排空本组剩余的 DONE。不同组不再共享可覆写的 GM，不需要全体锁步。一个 ACL 调用作为外部代次，结束前不能重用输入和输出。
