# 8 GB 内存所有权分析 · owned_memory_size 精确值

日期：2026-12-25。设备：一加平板 Pro（OPD2404 / caihong / SM8650），8 GB，B 槽 Arch。

依据：DarwinBoot `5243c68`（`DarwinBootPkg/Driver/MemoryWindow.h`、`WindowSize.h`、README）与 UniXNU 通用 ADT 生成器 `429d337`（`scripts/unixnu/devicetree.py`）对 owned 内存窗口的语义，结合本机 13 段 RAM 实测。只回答一件事：**8 GB 机的 `owned_memory_size` 及配套字段到底改成什么值。**

## 结论

| 字段 | 现值 | 8 GB 机应改 | 依据 |
| --- | --- | --- | --- |
| `owned_memory_size` | `0x200000000`（8 GiB） | **`0x180000000`（6 GiB）** | 本机高地址 RAM 跨度恰为 6 GiB；8 GiB 无地址空间可放 |
| `owned_memory_excluded_ranges` | **缺** | **64**（至少 2） | 6 GiB 窗口跨 3 段 DRAM、有 2 个空洞；无此表则窗口必须是单一连续 run |
| `owned_memory_outside_ranges` | 64 | 64（不变） | 低地址 1.4 GiB 交 `darwinboot-memory-outside` 远端 bank 驱动 |
| `owned_memory_outside_reserved` | 缺 | 待定（候选见下） | 固定地址被板级驱动占用的自由内存 |
| `vm_compression_limit` | 524288（8 GiB 池） | ~163840（2.5 GiB） | 8 GiB 压缩池 > 整机 7.26 GiB |

## 语义（代码依据）

- `owned_memory_size` → `/chosen/darwinboot-memory-size`：XNU 持有的**单个地址跨度** `[Base, Base+Size)`。合法范围 256 MiB–8 GiB、2 MiB 对齐（`DarwinWindowSizeValid`）。
- 起点选择（`DarwinWindowStart`）：需要一个**单一连续空闲 run** 容纳 `head = max(Size/64, 32 MiB)`（`DARWIN_WINDOW_RESERVE`），且满足 kernel 链接地址的 offset 与 Block 对齐；按"窗口内可用内存最多、再按地址更低"排序选起点。
- `owned_memory_excluded_ranges` → `/chosen/darwinboot-memory-excluded`：让窗口**跨 DRAM bank 空洞与固件保留内存**。无此表时窗口必须是单一连续空闲 run。
- `owned_memory_outside_ranges` → `/chosen/darwinboot-memory-outside`：窗口**之外**的最大连续空闲 run，交"距窗口太远、XNU 页数组够不着"的 DRAM bank 驱动。
- `owned_memory_outside_reserved` → `/chosen/darwinboot-memory-outside-kept`：上述 run 里固定地址被板级驱动占用的部分。
- 4 KiB 页下 bootstrap 表最多映射 6 GiB 是窗口上界（DarwinBoot README）；caihong 用 16 KiB 页（`[arch] page_size=16384`），此上界不构成约束，但**地址空间约束仍为 6 GiB**（见下）。

## 本机地址空间决定窗口上限

本机 13 段 RAM：低地址（<4 GiB，散碎）1391.6 MiB，高地址（0x880000000–0x9ffffffff）6042 MiB，两者之间隔 30 GiB 无 RAM 空洞。窗口是单一跨度，故只能落在高地址。

| 项 | 数值 |
| --- | --- |
| 高跨度 | `0x880000000–0x9ffffffff` = **6 GiB（6144 MiB）** |
| 3 段可用 run | 763 + 159 + 5120 = **6042 MiB** |
| 空洞 1 | `0x8afb00000–0x8afffffff`（5 MiB） |
| 空洞 2 | `0x8b9f00000–0x8bfffffff`（97 MiB） |
| 合计排除 | 102 MiB |
| 最大单一连续 run | **5 GiB**（0x8c0000000–0x9ffffffff） |

由此：

1. **8 GiB 现值不成立**：高 RAM 只有 6 GiB 地址跨度，低 RAM 相距 30 GiB，本机不存在任何 8 GiB 跨度可放窗口。
2. **即使 6 GiB 也跨 3 段 run**（最大单一 run 仅 5 GiB），所以必须补 `owned_memory_excluded_ranges` 才能让窗口跨空洞。现值缺这张表，等于要求"单一连续 8 GiB 空闲 run"，本机不存在——两处错误叠加。
3. **`owned_memory_size = 0x180000000`（6 GiB）** 恰等于高地址跨度，是最大且最优值，与 sheng 8 GB 参考（`0x180000000`）一致。窗口可用 6042 MiB，全局最优。

## 窗口放置

Base ≈ `0x880000000`（loader 按 kernel 链接地址取整）。`head = 6 GiB/64 = 96 MiB`，落在 763 MiB 段或 5 GiB 段均可满足。excluded 表需 ≥2 槽（2 个空洞）；取 64 与 sheng 一致、留足余量。

## 仍需确认（本次不定死）

- `owned_memory_outside_reserved`：caihong 是否有"固件标为自由、但固定地址被板级驱动占用"的区间，需真机 UEFI 内存表核对（候选：显示区 `0xd5100000` 43 MiB，见 [hardware.md](hardware.md)）。
- `vm_compression_limit` 精确值：163840（2.5 GiB）为 sheng 8 GB 参考量级，最终按本机 VM 压力模型定。
- 直连 UFS 路径的"14 GiB 高地址跨度"约束（[hardware.md](hardware.md)）与本窗口无关，但仍是该构建路径的独立障碍。

## 后续更正（见 [xnu-outside-memory.md](xnu-outside-memory.md)）

读 XNU 补丁后更正两处：

1. **低 RAM 消费已确认，不是 open 项。** caihong 的 XNU 补丁（`patches/xnu/opd2404-outside-ram-virtual-range.patch` + `opd2404-main-ram-aperture.patch` + `firmware/patches/darwinboot-opd2404-ram-aperture.patch`）已实现"窗口外低 bank 交给 XNU 采纳"的机制，并在 16 GB 机上真机验证：`XNU adopts all 32490 eligible low pages with zero refusals`、`532316160 bytes from lower banks`。8 GB 机的 1.4 GiB 低 RAM 会走同一机制，无需从 sheng 移植。
2. **`owned_memory_excluded_ranges` 在直连 UFS 构建路径里本就有**（`scripts/build_pad_storage_payload.py:1059` 会 `update(owned_memory_excluded_ranges=64, owned_memory_outside_ranges=64)`），只有静态 board.toml 里没写。所以"缺 excluded 表"仅指 board.toml 默认值，工作构建已带。

## 安全边界

纯离线源码 + 本机只读内存图（dmesg / 设备树）。不含设备序列号、AVB 哈希或其他唯一标识。未 flash、未切槽、未改 GPT、未写 UFS。
