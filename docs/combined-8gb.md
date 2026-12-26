# 8 GB + 256 GB 联合验证 · 2026-12-26

**决策**　保留 Stage 1 的 RAM 实验基线和 Arch。将 6 GiB 作为受约束的内存窗口候选。继续区分显示与启动阶段，直连存储仍不满足条件。没有生成供平板启动或刷入的文件。

[运行 51876853448](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51876853448) · [测试提交 57c1ef3](https://github.com/1126188417/caihong-macos-8gb/commit/57c1ef330c52861838b9868f80f52c990a487fdc) · 北京时间 09:21:38 至 09:25:42，4 分 04 秒。含准备步骤共 29 项通过，无失败或跳过。六份固件 SHA-256 前 12 位与上轮一致。

<details>
<summary>展开 Actions 摘要</summary>

```text
archive PASS H6 memory, display and storage arithmetic
Unicorn PASS Shared Unicorn 2.1.4
v14 PASS Synthetic ARM64 only
v15 PASS Synthetic ARM64 only
v16 PASS Synthetic ARM64 only
v18 PASS Synthetic ARM64 only
v21 PASS Synthetic ARM64 only
syntax PASS Pinned workflow, Python and Bash parsed
fetch PASS Source pins checked
overlay PASS 8GB Stage 1 memory map
bounded PASS 16,044 synthetic cases + negative controls
tools PASS Shared BaseTools
shim PASS BootShim assembled
probe preflight PASS 5 probe profiles + 3 invalid combinations
DDR vs Arch PASS 50 entries, 21 ranges and 3 negative controls
DXE host PASS 10 probe scenarios; 90 s timer; GOP BGRX 3000 x 2120, 12000 B/row
menu reset PASS Default menu action = cold reset at 60 s if reached
upstream PASS Pinned comparison source only
shared DTS PASS Pinned DTS include
source diff PASS Firmware + board DTS identical; kernel clock argument 19.2 -> 24 MHz
UFS rejection PASS BLOCKED as expected: 2 endpoints, occupied userdata, no triple, 14 vs 6 GiB
scanout PASS Both DPU sources require 25440000 B; 12032 B/row overlaps by 63488 B
generated ADT PASS 2 ADT profiles / 5974 MiB / outside test 113377280 B
interactive PASS 50 DDR / timer>simplefb / f49282be85cd
reset PASS 50 DDR / timer>probe>simplefb / f02cf5d3ada5
watch PASS 50 DDR / timer>probe>simplefb / d6d857326780
display PASS 50 DDR / timer>probe>simplefb / cbd0116ae354
keep PASS 50 DDR / timer>probe>simplefb / 93480528c60a
alpha PASS 50 DDR / timer>probe>simplefb / e1aa0b3065bf
```

</details>

## 这次接通了哪些环节

原有回归使用合成的最小设备树。新测试拿到两组板级输入，分别调用同一版本的 [UniXNU 设备树生成器](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/scripts/unixnu/devicetree.py)，把生成的 Apple 设备树（ADT）交给同一套 DarwinBoot C 函数。只在临时目录使用合成身份值和模拟 EFI 内存表。测试不启动 XNU，不运行完整 EFI，也不构建 APFS、GPT 或系统镜像。

- A 组使用 [d6e55af](https://github.com/breezeczz/UniXNU-caihong/tree/d6e55af82d1837190fa1b8ce22e22ba328f6c66d) 加现有 Stage 1 覆盖。B 组使用 [83d6ea5](https://github.com/breezeczz/UniXNU-caihong/tree/83d6ea5b9251d26afcfd7d17043fa1d9a4d85dca) 的板级输入作比较。六份固件仍由 A 组构建，未整体升级依赖。
- 两个提交的 `firmware/` Git 树和板级 DTS 完全相同。内核阶段的 DPU 代码有变化，不能据此认定早期黑屏已修复。
- `timebase-hz` 从 19,200,000 变为 24,000,000。新版 [porting.toml](https://github.com/breezeczz/UniXNU-caihong/blob/83d6ea5b9251d26afcfd7d17043fa1d9a4d85dca/porting.toml) 仍提及 19.2 MHz 通用计时器。内核参数和物理计时源是否对应有待核实。未修改时钟或压缩池参数。

## 6 GiB 模型

加载器要求初始 DRAM 地址为 `0x880000000`，跨度为 `0x180000000`，窗口内排除表与窗口外候选表各 64 槽。以 16 KiB 为页单位，主机用两个合成大小（159,596,544 和 377,700,352 字节）测试分配。只在内存中调整配置对象，临时生成 DTS 与 ADT。旧菜单实验不携带这里的 XNU 载荷，因此旧配置被拒绝不能解释此前黑屏。

| 每组的对照 | 检查内容 |
| --- | --- |
| 原配置 | A 的 4 GiB 及 B 的 8 GiB 原配置均不满足本加载器的 ADT 约束 |
| 三个独立反例 | 缺少排除表、窗口外表不足、窗口要求 8 GiB 均拒绝 |
| 两个模拟大小 | 两次分配均选择 6 GiB，排除 9 和 161 MiB 后余 5,974 MiB |
| 两次首选分配失败 | 两个大小均可回退至 5.5 GiB |
| 去掉低地址条目 | 窗口外候选字节数归零 |

每组 5 个通过路径、4 个预期拒绝路径。5,974 MiB 是该内存模型的窗口内覆盖量，未扣除内核与系统开销。Arch 报告的高地址总量为 6,042 MiB，对比口径见[硬件档案](hardware.md)。

### 窗口外内存

只给模拟 EFI 表加入保留的 7 段低地址 PadRam 和 3 段高地址 PadRam，加载器返回 7 段窗口外候选，共 113,377,280 字节（108.125 MiB）。测试逐项比对起点和长度，不代表 XNU 已接收。这一模型没有将 DXE 堆视作空闲。

另做了两项本地敏感性检查，未计入 Actions 行数。

1. 单独假设 DXE 堆全部空闲，加入 `[0xb8000000,0xd3a00000)` 后，候选升至 550.125 MiB。这是假设场景，不是实机上下限。判定可用量需要交接时的 EFI 内存表和 XNU 接收记录。
2. 保持候选窗口不变，将两组 ADT 的 `dram-base` 改为归档 Arch 最低地址 `0x816e0000`，先保留原跨度，再把 `dram-size` 扩为高地址末端减低地址起点。两个变体都在主机入口返回 10（结构或输入约束拒绝）。这模拟[直连脚本的地址重写](https://github.com/breezeczz/UniXNU-caihong/blob/83d6ea5b9251d26afcfd7d17043fa1d9a4d85dca/scripts/build_pad_storage_payload.py#L1016-L1041)，没有运行直连脚本。

## 256 GB 存储

该检查以**确认拒绝现有布局**为通过标准。块大小为 4,096 字节。磁盘最后一块 61,305,855，现有 userdata 最后一块 61,305,850。两处末块常量 123,786,234 和 123,785,983 均越界，不能把磁盘最后一块当作分区最后一块。

[直连代码](https://github.com/breezeczz/UniXNU-caihong/blob/83d6ea5b9251d26afcfd7d17043fa1d9a4d85dca/package/DirectUfsData.inc#L1225-L1234)要求相邻的 1 GiB、17 GiB 和至少 82 GiB 三段区域。归档 14 个分区间空隙为 0 块，现有分区不满足组合要求。Arch 根分区内部剩余空间不等于未分配空间。另有 14 GiB 高地址跨度检查和不同的 ADT 约定。仅改两个末块无法解决。测试仅计算容量及连续性，不创建或推荐新分区位置。

## 显示

两版 [DPU 代码](https://github.com/breezeczz/UniXNU-caihong/blob/83d6ea5b9251d26afcfd7d17043fa1d9a4d85dca/package/PadDpuScanout.inc#L1260-L1261) 都要求启动映射长度为 25,440,000 字节，按 2,120 行即每行 12,000 字节。与第二帧相隔 4,352 字节。代入 Arch 桌面每行 12,032 字节会重叠 63,488 字节。这是双帧模型中的反例，无法判定真机启动时正在扫描的地址或黑屏原因。下一项有用输入是[Arch 只读显示检查](dxe.md)或其他带有阶段标识的实机证据。

[合并测试入口](batch.md) · [测试逻辑](../tools/batch/combined.py) · [设备树与内存对照](../tools/batch/window_probe.py) · [首页](../README.md)
