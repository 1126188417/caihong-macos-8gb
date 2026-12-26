# 第十六轮 · 用驱动回读当次构建的压缩卷

[macOS 作业](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51981491713) · [Linux 对照](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51980250087) · [原始 H3](../.github/workflows/caihong-8gb-h3.yml) · [上轮报告](round15-results.md)

**实机仍为 NO-GO。** 不提供启动镜像，不连接平板，不改动私人备份和槽位。两个作业共用同一份[驱动回读程序](../tools/r16/packed_checks.h)，输入与验证范围不同。

## 实测结果

[首个作业](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51979552900) 等待 15 分钟后取消，未分配运行器。改用 macos-latest 并在脚本中核验系统 26 和 ARM64。[成功作业](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51981491713/job/160718775170) 使用 Xcode 26.6（17F113），运行 9 分 35 秒。列出 163 个补丁，原生内核链接及严格预链接通过，无缺失符号或占位符号。测试使用合成的 8 GB ADT，仅检查了三个签名头，没有验证完整系统卷。

| 项目 | macOS 运行器实测 |
| --- | --- |
| 预链接 ARM64 内核 | 142,770,176 字节 |
| 内核 SHA-256 | `863eba25cb687ca77e290cd2aa29b75b3302467e32c61e9a38405a9e84e10021` |
| 压缩卷 / 逻辑卷 | 39,609,000 / 268,435,456 字节 |
| 驱动回读 | 256 块与 255 个跨块边界通过，766 次解压，工作区 13,376 字节 |
| 读回结果 | FAT 全卷一致，重新提取的内核摘要与本次预链接文件相同 |
| 主机加载器模型 | 10 段，常规 head 260,259,840 字节，压力模型 478,363,648 字节 |

文件大小和压缩卷大小与旧 H3 相同，但[旧 H3 内核摘要](evidence/ci.json)以 15d3ef64 开头，和本次不同。尚未定位跨构建差异，不能声称可以逐字节重现。临时文件不导出，下一次必须重建。驱动和加载器是主机测试，未执行 ARM64 内核。

## 当次 XNU 的验收方法

[独立工作流](../.github/workflows/caihong-r16.yml) 通过 [prepare.py](../tools/r16/prepare.py) 校验 H3 全文件 SHA-256 并提取前五个步骤，保留原有源码版本、输入核对、预链接和分块验证。工作流只修改运行器上的临时脚本，在 H3 压缩卷清理前执行 [readback.py](../tools/r16/readback.py)。没有改动 H3 原工作流。上游版本更新时须复核脚本和驱动行区间。

1. 将压缩卷放在合成的 513 字节前缀和 17 字节尾部之间，创建只含 chosen 节点的主机测试树。
2. 板级 PadInitrdDxe 调整树副本。共享 UniXNURamDiskDxe 通过模拟的 EFI 服务调用 BaseTools 解压，检查发布的块设备只读且大小准确。
3. 用 RamBlockRead 顺序读取 256 个 1 MiB 块，和同次原始 FAT 逐字节比较。再逆序跨越 255 个边界，各读 1024 字节。预期 766 次解压，包括首次发布时预读。
4. 从驱动读回的 FAT 副本提取 kernel.macho，核对其 SHA-256 与同次预链接文件和构建回执一致。旧 H3 的摘要不能代替这一步。所有二进制留在临时运行器，工作流不上传产物。

## Linux 对照

[运行 51980250087](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51980250087) 共 77 项通过。新增两项覆盖读取程序及 USB 快照依赖。[对照测试](../tools/batch/round16.py) 使用 256 个彼此不同的重复字节块，核验 255 个边界和整卷摘要。在从零编号的块 113 改错一个参考字节，读取程序准确报告首个不匹配块。这里没有真实 FAT 文件目录或 XNU。

## 地址与使用时段

以 [R15](round15-results.md) 的固定末端为对照。备选模型把输入卷的末端限制在模拟树之前，并比较无前缀、513 字节、18,460,672 字节三种情况。差额扣除内核文件、1 MiB 块缓存和主机解压工作区。按本轮实测压缩卷 39,609,000 字节、内核 142,770,176 字节、工作区 13,376 字节计算，三种情况下最小差额为 47,647,680 字节。

47,647,680 字节是把内核按文件长度计算的差额。加载器模型中的 head 还包括前缀、使用量和窗口预留，属于另一阶段。若要求常规 head 与压缩卷同时完全放入同一个 256 MiB 窗口，单是两项就超出 31,433,384 字节。实际是否同时占用同一窗口未知。

这只是半开区间比较，不能直接用作平板地址。仍未证明实际引导器能采用这种摆放、树的位置和最后一次使用时间、每个内核段的内存需求及保留区归属。源和内核若同时占用同一窗口起点仍会相交。没有改变旧汇编对 16 MiB 的约束。

## 黑屏后能否得到记录

[驱动依赖](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadUsbLogDxe/PadUsbLogDxe.inf) 要求 DXE 的 Advanced Logger 和 USB Device 两个协议。当前默认配置没有启用这个导出驱动，未证明设备端协议提供者或主机接收器可用。

[导出源码](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadUsbLogDxe/PadUsbLogDxe.c) 在 USB 启动前一次性截取最多 256 KiB，头部是 PADLOG01 加长度，连接与发送轮询共享 15 秒预算。导出尝试结束后会请求系统复位。该时间预算不能保证其他调用不会卡住。静态检查没有执行驱动或调用复位。即便 USB 日后可用，它也无法在 DXE 未到达时主动发出记录。一次重启不能证明快照已送达。

下一步需要把内存摆放假设与实际装载器行为对照，分开验证返回 Arch 的证据、黑屏独立接收和故障后恢复。在这些问题解决前不试启。
