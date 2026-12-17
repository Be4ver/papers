# P18　预排成 L0 的分形并比较直接搬运和 L1 中转

仅在 C220 独立库中启用的单流方案，沿用 P2 的 ABI、GM 所有权与计时器。20 AIC 与 40 AIV。检查阶段先用 1、3、7 组。每个输出由一个 AIC 完整计算，输入只读，单个批次，K 整除，禁止保护、条带和双流。W=BM 或 BN 取 128、256，另一个取剩下的值。TK 在 float 和 half 时分别是 32、64，C0 是一个 32 B 数据块的元素数。pa、pb 为 2 位掩码，A 用低位，B 用高位。pa 表示预先排成 L0 顺序的操作数，pb 表示绕过 L1 的操作数，pb 必须是 pa 的子集。pa=0，pb=0 仍为原调用。

## 生产与消费

1. 先以 2G 个 AIV 调用 ar_pack，完成所有分量和布局转换。与 P2 一样，外层是标准整块，每个物理 L1 面板一个或两个 TK，双乘为 Q 后 P。只有一次读端口和一份写回，每个逻辑数据块有唯一写入者。未改动的一侧使用块内 NZ。改动的 A 侧以 [BM/16,TK/C0,16,C0] 分形储存，每 512 B 对应 16 行。UB 内先按 NZ 分组，在 MTE3 上按 16 行组重排。B 侧以 [TK/C0,BN/16,16,C0] 分形储存，每个连续的 32 B 为同一列在 K 方向的 C0 个元素。使用 TransDataTo5HD 和 16 行整块覆盖。AIV 每侧沿用 P2 的 TQue 管理 MTE2、Vector、MTE3 的生产消费和缓冲归还。路由使用 chunk 高位，GM 中各块按 plane 和外层块号索引，互不覆盖。每个形状和数据类型均先核对打包后字节和 CPU 排列再验证 GEMM。
2. GM 阶段结束凭同一 ACL 流的任务依赖发布。只有 ar_cube 启动后 AIC 才能读取。不在单任务内部等待未启动的 AIV 或 AIC。计算采用 Mmad、首条初始化、后续原地 FP32 累加、末条 unitFlag=3，FIX_M 0 保护新输出重写，结束排空。
3. 旁路读取经 LoadData 2D，512 B 连续分形，单步 32 或 64 个分形。对 L0 槽 t=0 或 1，每次从 M_MTE2(t+3) 领取空槽，直接写一侧或两侧，写毕以 MTE2_M(t) 发布，MMAD 前消费。MMAD 执行后归还 M_MTE2(t+3)。初始化给两个槽各发一次空闲，退出前逐一等待。两侧均旁路时不提交 L1 或 MTE1 传输。根据 CANN 8.2.RC1 的 tikcfw/impl/kernel_event.h，GM→L0A/B 对应 MTE2_M 和 M_MTE2，dav_c220/kernel_operator_mm_impl.h 的 LoadData2DGM2L0ACal / BCal 直接调用相应 GM 搬运指令。
4. 经 L1 的一侧仍用 S 个 P2 槽，写前 MTE1_MTE2(s) 领取，MTE2_MTE1(s) 发布。预排格式使用 LoadData 2D 连续读取该物理 TK，NZ 侧仍按 P2 的 3D 方式。该片最后一次 MTE1 读完释放 L1。L0 槽 t 的本地依赖是 M_MTE1(t+3) 和 MTE1_M(t)。两种传输并存时，M 必须等到两条通路各自完成后才读取 L0A/B。同一调用内每个输出的 K 方向不改变顺序。
5. 每次提交完成才允许重用 GM。单边旁路与双边旁路都以旧版对照同输入同输出。比较原生 FP32、原生 half、FP32 输入单项、双乘。当前假设是减少 MTE1 传输可能节能，但 L0 只有两级预取，搬运等待和 B 转置也可能使性能下降。无跨核标志，任何核均可在完成自己的点集后退出。

参考 [Ascend C 的 2201 至 3510 架构迁移说明](https://asc.gitcode.com/guide/cross_gen_migration_guide/3510_arch_migration/2201_to_3510_guide/basic_api_migration.html) 中 2201 示例、[矩阵计算分形](https://asc.gitcode.com/guide/programming_guide/programming_model/ai_core_simd_programming/cpp_tensor_programming/cube_matrix_computation.html) 和 [32 位与 16 位转置规则](https://asc.gitcode.com/api/SIMD-API/c_api/vector_compute/vector_permute_sel/asc_transto5hd.html)。该路径不可直接假定适用于其他架构。
