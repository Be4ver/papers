# V1 调用协议

逻辑设备 0，G 个逻辑核 (1..20)。独立 encode 使用 2G 个 AIV，multiply 使用 G 个 AIC。混合 launch 中 lane=2*core+aiv_id，core=0..G-1。每次提交的描述由主机 Plan 和不可变的值参数、GM 参数组成，隐含 epoch 为单流提交序号。输入 A、B 行主序 FP32，M、N、K 是补零至 16 倍数后的物理维度，尾部零参加计算，取左上角有效 C。每个样本每侧各一份或跨 batch 共享，GM 最少 32 B 对齐。PA/PB 分配等大字节空间，单项只用前半，双分量按 P 平面、Q 平面排列。C 为 FP32。L1/L0 以当前 tile 为有效范围。

|阶段 ID|执行者与范围|发布及回收|
|---|---|---|
|1|AIV i 负责从 i 开始步长 2G 的 UB 片段，读 FP32，写不重叠的 P/Q|TQue MTE2→V→MTE3，依赖的 FP32 操作与 Cast 由 PIPE_V 隔开。MTE3 完成后可复用 UB|
|2|AIC i 按输出 tile 序号模 G 独占，K 全段|同流 kernel 完成表示所有平面 READY。MTE2→MTE1→M 队列管理每一份双缓冲，unitFlag 2 保持，3 交给 FIX。FIX 独占写 C|
|3|同流下一次调用或主机|流顺序确保前次读者都释放后才能重写 GM，主机等待同步后读 C。无跨 invocation 常驻布尔标志|

外部不得并发修改工作区。零任务参与者在独立 launch 不涉及集合等待。API 依据见原工程 versions/910B3_8192_20261214/FP32_mixed_stream3 中 llt_aic.hpp 的 Multiply、Store 与 llt_aiv.hpp 的 SplitPanel，编译器取服务器 CANN 8.2.RC1。
## 分块布局扩展

order ≥100 选用 128 的整块，A 为 [M/128,K/128,P或Q,128,128]，B 为 [N/128,K/128,P或Q,128,128]，组件从 P 到 Q。单分量省去组件轴。每片为 16/32/64 行，AIV 的任务号确定唯一的片内行和块。AIC 一次连续读取多个 128×128，ND→NZ，按 K 块分别取组件。FP32 同样可以用这个打包顺序。融合时只在 A 方向切段，段边界对齐整块。

## 混合 V1

Phase 4 各 AIV 先编码全部 B，再依次编码 A 行段 r，使用独立的全局地址。相邻 r 使用不同信号槽。40 个 AIV 的 MTE3 在 mode 0、flag 2 集合后，按 mode 2、flag 3/4 通知本地 AIC。每个 AIC 等待本地发布，负责当前行段独占 tile。Phase 5 使用 FIX 完成后 mode 2、flag 8/9 回执给本地两条 AIV，AIV 复用同一个信号槽前消费回执。最后清空所有回执。各端相同步数，空闲端仍参加。不会覆盖已发布平面，跨核读取不依赖本地回执。跨 launch 完成依靠流。依据 llt_custom.cpp 的 VectorBarrier、3、8 协议。可选 trace 记录每端等待发布或回执的本地 SYS_CNT 时间和总时间，不用绝对时钟跨核相减。
## 紧密输入和缩放

Phase 6 单独 AIV launch 将紧密 ND 的行分配给 id, id+2G, ...。DataCopyPad 处理非 32 B 整行，额外 8 个元素和尾行显式写零。反向按逻辑宽裁剪，先后都由同流顺序发布。Phase 7 可选的 FP32 二次幂缩放，32×128 的不相交小片，按 128 行的 A 系数和 128 列的 B 系数，输出乘两个系数乘积的倒数。只读系数表由主机在启动前发布，最后一次 RMW 读写同一独占片，执行顺序由 TQue 保证。
## 加法顺序与协议版本

Plan 整数域 m,n,k 为物理尺寸，rm,rn,rk 为逻辑尺寸，batch、share、cores 给出调度归属。alg 决定数据解释，tm/tn/group/order 决定块与遍历，chunk/stripe 决定生产者分片。scope、repeat 决定主机事件边界和序列长度。a 和 inv 均按 FP32 值传入。主机在同一 ACL 流内串行发布 Plan V1 的标量副本，参与者不轮询 GM 状态。GM 参数按 X、Y、C、PA、PB、可选诊断、紧密 X、紧密 Y、紧密 C、可选缩放表顺序传递。阶段编号只表示程序位置，诊断区每端点独占 128 字节，前两个 uint32 分别为总计和等待 ticks。

扩展构建增加 alg 7，要求同一 A 行内 chunk 整除 K，把 P、Q 写在 [M,2K] 的同行，B 写为 [2K,N]，复用单项 AIC 与一个最终 FIX。alg 8 分三个完整 K 遍历，发布规则同独立核，不需要额外工作区。共用算子源码将分量、布局和顺序作为参数，避免四份实现各自演变。

对应 SDK 原语和验证出处

- 历史 AIC 路径（本地归档） 包括 SetHF32Mode、Nd2NzParams、LoadData3DParamsV2Pro、Mmad、FixpipeParamsV220 和 unitFlag。
- 历史 AIV 路径（本地归档） 包括 SplitPanel 的 CAST_RINT、CAST_NONE 和依赖屏障。
- 历史混合入口（本地归档） 包括 CrossCoreSetFlag 的模式 0 与 2、CrossCoreWaitFlag 和 GetSystemCycle。
- 原 GEMM 的 Compute（本地归档） 包括短 MMAD 的 PIPE_M。CANN 8.2.RC1 中 compiler/tikcpp/tikcfw/interface/kernel_struct_data_copy.h 声明 DataCopyExtParams 与 DataCopyPadExtParams。实际非对齐双向搬运见 [layout.cpp](layout.cpp) 和 实机回归日志（本地归档）。
- ACL 事件的历史用法（本地归档） 和 [本项目主机端](host.cpp) 对应 aclrtRecordEvent、aclrtEventElapsedTime、同步与页锁定拷贝。厂商使用安装目录 include/aclnnop/aclnn_matmul.h 与 include/aclnn/acl_meta.h 的可复用执行器。
