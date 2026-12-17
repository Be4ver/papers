# Ascend C 调用协议 V2

独立于原工程的试验区。CANN 8.2.RC1，AArch64，毕昇 clang 15.0.5，DAV C220 Cube 与 Vec，ACL 单流直接启动。物理 7 对应逻辑 1。默认 G=20，阶段 V 使用 2G 个 AIV，阶段 C 使用 G 个 AIC。缩减测试 G=1,3,7。不同核无共享写。单独提交按 ACL 单流顺序保证前驱所有 GM 写入在后续读取前完成。

调用的描述符由主机 PlanV2 加 GM 指针、提交序号构成。host 的 epoch 为单流操作次序，核内阶段号为逻辑 tile 号及 K 分组号，通道和单侧共享由 alg、share 给出。输入矩阵为紧密 ND [batch,M,K] 和 [batch,K,N]，share=1 或 2 的对应侧只有一份。AIV lane 属于 [0,2G)，AIC id 属于 [0,G)。GM 区由 ACL 分配，首地址满足 32 B 对齐。快速路径上的块必须完整，M 是 BM 的倍数，N 是 BN 的倍数，物理 K 是 L1 深度的倍数。P/Q 共用大小不超过原 FP32 输入的空间。每个 C 位置只写一次。另有 V1 对照，协议见 contract.md。

|阶段|参与者及布局|有序交接|
|---|---|---|
|V0|主机提交，FP16 紧密输入或 FP32 原始输入|拷贝完成后工作区 FREE，输入 READY|
|V1|AIV 对 A 与 B 划分不交叠的连续若干行，宽 L 或 BN，TQue 双缓冲读入 UB|MTE2→V→MTE3 的 FIFO 内部事件和依赖向量指令间的 PIPE_V。A 为 [M/BM,K/L,BM,L]，B 为 [N/BN,K/L,L,BN]。布局 0 为全 ND，1 为两侧分块，2 为仅 B 分块，3 为仅 A 分块。FP16 原生重排不使用加零改变位模式|
|C0|同一 stream 上的下一次 launch。AIC id 以 G 步长独占输出块，读同一 K 序列，写 FP32 ND|所有 AIV 写入完成后由 ACL 发布 READY，无跨 launch 可过期布尔量|
|C1|MTE2 按第 s 个 L1 槽读入两侧并 ND 转 NZ|MTE1_MTE2(s) 初置 FREE，MTE2 取后才写。MTE2_MTE1(s) 发布整片，最后一次读两侧的 LoadData 完成后才返还槽位|
|C2|MTE1→Cube，L0A/L0B 两个槽|M_MTE1(t) 初置 FREE，MTE1 取后写。MTE1_M(t) 表示两份操作数 READY，MMAD 完成后 M_MTE1(t) 返还|
|C3|同核 L0C 128 KiB。首条 MMAD 初始化，其余 FP32 累加。unitFlag=2 保留，3 交给 FIX|同一输出槽下一次开始写之前须消费 FIX_M 释放事件。退出前所有槽均回收，尾核无任务也会初始化、回收本地事件|
|V2|主机等待流完成或继续同流计算|DONE 后同流覆盖 GM，所有跨流复用由调用方禁止|

事件依据来自本机 CANN SDK 的 basic_api/impl/kernel_operator_conv2d_base_impl.h、highlevel_api/impl/matmul/stage/copy_cube_in/copy_tile_to_cube/data_copy_wrapper_using_ub_nd.h 和 highlevel_api/impl/matmul/resource/cube_out_buffer/cube_out_buffer_unit_flag.h。MMAD、Load3D、unitFlag、FP32 Fixpipe 沿用同目录 cube.hpp 所用接口。每个本地信号槽只服务一个发射/消费序列，每次发布由唯一等待者取走。首轮试验中没有任何自旋或跨核控制依赖。
## S2 扩展

M_MTE1 事件 0、1、2 由 TPipe::Init / Destroy 预置和回收，见本机 basic_api/impl/kernel_tpipe_impl.h。手动流水独立使用 3、4。L0A/B 均以 32 KiB 为槽跨度。普通 L1 双/四槽分配在 A、B 各 256 KiB 内。style=1 仅用于 ND 矩形块，大边操作数按 L、窄边操作数按 2L 读取，奇偶两组共同消费窄边。MTE1_MTE2 的 0、1 号在每个大边槽完成后释放，2、3 号表示窄边槽，只在两组均完成后释放。两侧联合 READY 用 MTE2_MTE1 的 0、1 号，大边每次均装入，成对的第二块不重复装入窄边。全程没有跨核标志。布局 4、5、6 分别是 AB、仅 A、仅 B 的块内 NZ，另一侧仍为块内 ND。由 V 完成 32 B 单元跨行收集，MTE3 按不相交行范围写 [物理列 / C0, 物理行, C0]，C0=32/输入字节，AIC 使用无需转换的连续 L1 拷贝。
## S3 预取与驻留

style 2 将当前 tile 最后一组的空闲加载位置分配给下一个 tile，首尾按本核实际任务数截断。style 4 对同一段内的 K 方向 MMAD 手工展开两次，要求 L 为 2 TK 的整数倍。style 5 预填 S−1 组，跨输出块滚动，每次最多有 S 个未释放的槽，MTE1 对相同槽的最后一次 LoadData 后才发布可写事件。style 3 限 128 方块批处理，预留 A/B 各 256 KiB，首块加载时共享侧按逻辑 K 段保存于互不重叠的 L1 区域，后续批次只对另一侧滚动，读取两侧必须等待对应的 MTE2_MTE1。共享侧不会再写，读依赖由首次加载所在的 MTE2 FIFO 保证。增加每侧 L1 容量限制。所有路径默认关闭 HF32。
## S4 MIX 交接

ar_overlap 固定 256×128 的全块打包路径。cuts 的低 16 位是行条带高度，高 16 位是首轮 B 每次新编码列数，0 代表整幅。前 ceil(N/cols) 个 epoch 只计算第一个行带依次与各个列带的交，随后每个新行带读已经完成的所有 B。每个输入和输出有唯一写入者，GM 对应位置在该次算子退出之前不覆盖。每个 epoch 对全部核生效，尾波无 tile 的 AIC 也会参加。40 个 AIV 在 MTE3 端做 mode 0 全体屏障 2，随后按 mode 2 对配对 AIC 发送 READY(3+i%2)，AIC 消费后由 FIX 发送 DONE(8+i%2)。AIV 要复用信号槽前消费对应的 DONE，出口排空两槽；跨核协议沿用先前已实测的 MIX 方案。仅诊断时分配 GM trace，每核独占 128 B，记录总系统计数、标志区段计数、首次等待及 epoch 数，计时汇总不用 trace。
## S5 双 ACL 流

描述符中的 stripe 为负值时，其绝对值保存与 S4 相同的两个分割参数 r、c，均为严格内部分割点。第一个流上编码 A[:r] 和 B[:,:c] 并发布 gate0，辅助流获取后先写 B[:,c:] 并发布 gate1，再写 A[r:] 并发布 gate2。主流在第一个矩形 [0,r)×[0,c) 运算完成、gate1 到达后继续计算 [0,r)×[c,N)，再获取 gate2 计算 [r,M)×[0,N)。通过最后一个门后辅助流上已无工作。每次读写同一区间之前都有同流顺序或显式的 record/wait，事件重新记录之前前一轮已经同步。辅助 stream 和事件句柄同主流一样视为可复用资源，在首轮前创建，退出前同步销毁。所有实际 launch、记录与等待操作均在计时区间。诊断模式采集 3 个生产结束门、2 个消费结束门和总时长，常规测量不带后两门。操作见 CANN 8.2.RC1 acl/acl_rt.h 中 aclrtRecordEvent、aclrtStreamWaitEvent、aclrtSynchronizeStream。
初版的辅助流门读取产生 ACL 107006。使用同流起点依然失败。S5g 使用不参加 wait 的独立诊断事件并在取时间前同步辅助流，测试通过。诊断改在辅助流等待 gate0 后放置单独的起始标记，phase[1]、phase[2] 只报告相对此标记的累计耗时，不能与主流时钟直接按时间戳相减。phase[0,3,4,5] 为从主流起点经过的实际时间。
## S6 同核跨输出块复用

style 6 沿 N 方向每 group 个输出块共享一块完整 A，style 7 沿 M 方向共享 B。共享侧 K 片段按 K 起点定位，要求单侧全 K 乘以该侧块宽和元素字节不超过 256 KiB。另一侧仍按 S 槽滚动。每组第一块一次装入全 K，后续等待滚动侧输入就绪。下组覆盖常驻侧之前使用额外的 MTE1→MTE2 事件 4 等待本组最后的所有 LoadData，不依赖两侧槽号相同。每组由唯一 AIC 负责，禁止与批处理和条带组合。style 8 和 9 在多槽和单级预取时先发 B 再发 A，原有 READY 只在两侧加载之后发出。
## S7 编码路径

chunk 低 16 位仍为处理元素数，高位 route 的 bit0 和 bit1 分别允许 A 和 B 的多个 AIV 沿相邻列片协作。新映射是 line、column 对完整片集合的双射。bit2 只在 rot128 允许用 CANN kernel_operator_vec_ternary_scalar_intf.h 的 Axpy(float,float,float) 把原始 UB 输入就地更新成 X−a·P，随后用 inv 乘回暂存区再向下转换。有限 P 的 11 位有效数乘上 127/128 在 FP32 精确表示，专门验证新旧路径逐字节一致。队列释放与跨核协议不变。
## S8 生命周期公平性

每次调用 measure2 执行若干轮。S5g–S7 的双流方案重新申请辅助流、标志并在函数结束后销毁，虽在 ACL 区间外，可能对短组连续负载的频率产生偏差。自 S8 起两个流、计时与同步事件均在进程 ACL 初始化时统一创建，在 finish() 同步后销毁。每个采样仍然记录并等待门，整个进程单线程调用、前一轮已等待主流全部完成，确保无事件重用竞态。S5g–S7 必须单列，不能与修复后样本合并。
