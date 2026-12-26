# 第十五轮 · 压缩卷驱动、内存使用时段与黑屏日志

[代码](https://github.com/1126188417/caihong-macos-8gb/commit/444c67b1901296de1837331825917e23f6198050) · [运行记录](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51977165980) · [上轮评审](round14-results.md)

本次作业耗时 4 分 42 秒，75 PASS，0 FAIL，0 SKIP。原有 71 条通过摘要逐条一致。[首次运行](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51976354569) 遇到主机 EFI 状态声明顺序错误和构建文件匹配过窄的问题，已修复并完整重跑。

**继续暂停实机试启。** 这轮没有对平板做任何操作，没有制作启动镜像。使用的是固定版本驱动源码、模拟 EFI 服务、主机解压库和合成数据。

## 压缩卷如何读到数据

前一轮的原始 FAT 测试保留原样，遇到压缩路径仍会停止。本轮另编译一份压缩模式的主机程序，由 [测试入口](../tools/batch/round15.py) 从固定版本文件中取出驱动函数，按下列顺序执行。

1. [PadInitrdDxe](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadInitrdDxe/PadInitrdDxe.c) 识别 UNXNFAT1，检查连续索引，在需要时复制并收窄 FDT 中的起止值。
2. [UniXNURamDiskDxe](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.c) 读取更新后的树，实际调用 ReadPackedChunk、RamBlockRead 和 RamBlockWrite。测试检查是否发布只读块设备，不能只看入口返回值。
3. [主机适配层](../tools/batch/packed_codec.h) 用同一固定版本 BaseTools 的 EfiGetInfo 和 EfiDecompress 实现服务接口。编码使用 TianoCompress 的 UEFI 模式。没有执行目标机 EFI 解压协议二进制。

[主机断言](../tools/batch/packed_checks.h) 覆盖 12 个场景。四组成功路径包括无前缀、513 字节非对齐前缀加 17 字节尾部、最大扫描前缀 18,460,672 字节和末块仅 512 字节。八组异常包括扫描范围多一字节、截断、缺少解压服务、块数异常、偏移错误、块大小不符、索引长度过短和首块解压长度不符。板级拒绝时本测试停止，不据此推断真实 DXE 调度器一定阻止其他驱动继续。

完整样本有 256 个逻辑块，每块 1 MiB。四种重复字节模式循环排列，逐字节逆序回读，另检查一次缓存命中、跨块读取、越界和只读行为。该数据容易压缩，不能用它的压缩率估计真实内核体积，也不覆盖所有内容损坏。

## 内存在哪些时间不能复用

| 时段 | 必须保留的内容 | 仍缺的证据 |
| --- | --- | --- |
| 引导器装载和入口检查 | 仍在运行的指令、源、完整 FDT 与输入卷 | 实际 PC、X0、可读范围与目标归属 |
| 板级扫描 | 原树与带前缀的卷，必要时还需新树副本 | 实机分配和两驱动调度顺序 |
| 按块读取 | 压缩源、索引、1 MiB 缓存和解压工作区 | 最后一次读取结束前不能回收源 |
| 内核装载 | 还会被访问的上述内容和每个实际加载段 | 文件长度不足以确定段的地址和持续时间 |

沿用 H3 历史压缩大小 39,609,000 字节、固定末端及 V18 模拟树，分别加入 0、513、18,460,672 字节前缀。三个模型都覆盖全部 149,050 字节模拟树。不能据此认定实机已经出现同样的覆盖。256 MiB 窗口的部分预算扣除最大前缀、压缩卷、4096 字节尾部、内核文件、缓存和本次主机工作区。主机解压工作区为 13,376 字节，此部分预算剩余 66,529,560 字节。未计内核段展开、对齐、树副本、页表、其他分配及保留区，不能作为可用物理内存证明。

## XNU 同作业联合验证的可行性

[H3](../.github/workflows/caihong-8gb-h3.yml) 的板级仓库、UniXNU、DarwinBoot 和 Mu 工具源码版本与本轮一致。H3 自身还需要 macOS、Xcode、指定内核输入和策略材料。当前 Ubuntu 作业没有重新构建 XNU。旧 H3 仅留回执，不能从摘要还原文件。

下一步宜在 H3 的 h3_volume 中、h3_chunks 成功后且临时文件清理前，加入适用于 macOS 的主机读取程序。将本次生成的压缩卷交给驱动，按块与本次原始 FAT 逐字节核对，随后核对卷内 kernel.macho 摘要。当前测试程序硬编码合成字节断言，不能直接把它当真实卷校验器。只需要输出摘要、块数和首个失败位置，源码版本一致不保证产物一致。

## 黑屏诊断

本次交互版的 PadInitrdDxe 有 5 份匹配的构建文件，检出 BaseDebugLibAdvancedLogger。该名称本身不能证明接收端工作。

[板级配置](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/caihong.dsc) 指定空的 AdvancedLogger 硬件端口库，关闭 NVRAM 日志定位器，USB 日志探针默认值为 0。[AdvancedLogDxe](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Driver/AdvancedLogDxe/AdvancedLogDxe.c) 注册菜单插件，要求图形输出和有效区域，使用二维码和定时器。菜单未到达或屏幕无输出时，无法依赖该插件取回日志。内存中可能有记录，复位后保存及独立外送均未证实。

没有取得可以在黑屏、菜单未运行和系统复位时独立工作的物理接收路径。仍需分开验证恢复能力和启动阶段证据。无需重新采集 GPT 或分区摘要。
