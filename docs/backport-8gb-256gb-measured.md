# 8 GB + 256 GB 最小改动集 · 本机实测数值

日期：2026-12-25。设备：一加平板 Pro（OPD2404 / caihong / SM8650），8 GB + 256 GB，B 槽 Arch。

本页输入全部来自**本机运行中的 Arch**（`/sys/block`、`/proc/device-tree`、`dmesg`、`/proc/iomem`），非合成数据，非脱敏历史快照。只回答一件事：backport 最小改动集里每个字段，在本机上到底改成什么值。上游固定版本与 [backport-8gb-256gb.md](backport-8gb-256gb.md) 一致（caihong `d6e55af`，sheng 主分支）。

## 结论摘要

1. **存储不是"换三个数"，是两处各一个末块常量。** `first_lba` 和 `lba_bytes` 在本机已经正确，只需改末块；但末块在两个文件里各写死了一次（`board.toml` 的 `last_lba` 和 `DirectUfsData.inc` 的 `kPadDataLast`），两处都越界，都要改。
2. **`owned_memory_size` 字段已存在，不是 backport 文档说的"无"。** 现值为 `0x200000000`（8 GiB），大于本机全部可用内存 7.26 GiB，物理上不成立，是第一个必须改的内存字段。
3. **sheng 的 6 GiB 固定窗口不能照抄。** 本机最大连续高地址块只有 5 GiB（`0x8c0000000–0x9ffffffff`），窗口必须 ≤5 GiB，且基址用本机地址。

## 实测采集（只读命令）

```bash
# 存储
lsblk -o NAME,SIZE,PARTLABEL
cat /sys/block/sda/size                      # 490446848（512 B 扇区）
cat /sys/block/sda/queue/logical_block_size  # 4096
cat /sys/block/sda/sda14/start               # 30152544（512 B 扇区）
cat /sys/block/sda/sda14/size                # 460294264（512 B 扇区）

# 内存
dmesg | grep -A15 "Early memory node ranges"  # 13 段 RAM 权威来源
```

## 存储：确切数值

盘总块 = 490446848 / 8 = **61,305,856**，末块 = **61,305,855**。sda14（userdata，Arch root）= 块 3,769,068–61,305,850。

| 文件 · 字段 | 现值 | 本机实测 | 改后候选 |
| --- | --- | --- | --- |
| `board.toml [userdata] first_lba` | 3769068 | 3769068 ✓ | 不变 |
| `board.toml [userdata] lba_bytes` | 4096 | 4096 ✓ | 不变 |
| `board.toml [userdata] last_lba` | 123786234 | 越界 | ≤61305855；若沿用当前 userdata 范围则 =61305850 |
| `DirectUfsData.inc kPadDataLast` | 123785983 | 越界 | ≤61305855 |

越界量（对盘末块 61305855）：`last_lba` 超出 62,480,379 块 ≈ 255.9 GiB；`kPadDataLast` 超出 62,480,128 块。两者相差 251 块，是两个不同常量，别当同一个。

**前提约束**：本机 sda1–14 已全部分配，无空闲分区。macOS 数据卷要落盘，只能取代 sda14（当前 Arch root）。项目现规则禁止 flash / 改 GPT，故本改动目前只用于定布局数值，不构成刷写授权。

## 内存：确切数值

13 段 RAM 实测合计 **7,433.6 MiB（7.26 GiB）**，与归档 inputs.json 一致。高地址（≥0x800000000）合计 6,042 MiB，低地址 1,391.6 MiB。

| 文件 · 字段 | 现值 | 本机约束 | 改后候选 |
| --- | --- | --- | --- |
| `board.toml [payload.adt] owned_memory_size` | `0x200000000`（8 GiB） | > 整机 7.26 GiB，不成立 | ≤5 GiB（最大连续高块），精确值待所有权分析 |
| `kernel_args vm_compression_limit` | 524288（8 GiB 池） | > 整机内存 | ~163840（2.5 GiB，sheng 量级） |
| `owned_memory_outside_ranges` | 64 | sheng 另设 `excluded_ranges=64`、`outside_reserved` | 按本机保留区补（见下） |
| DTS `memory@a00000000` reg | — | 13 段已与本机一致 | 不变 |

最大连续高地址块：`0x8c0000000–0x9ffffffff` = **5 GiB**（5120 MiB）。其下 `0x880000000`（763 MiB）与 `0x8b0000000`（159 MiB）合计 922 MiB，中间有空洞，不能与 5 GiB 块拼成 sheng 那种 6 GiB 连续窗口。

`sheng board.toml` 参考值：`owned_memory_size=0x180000000`（6 GiB，另有 `0x130000000` 4.75 GiB 一处）、`owned_memory_excluded_ranges=64`、`owned_memory_outside_reserved=["0xd0000000:0x70000"]`、`vm_compression_limit=163840`、`timebase-hz=24000000`。其中时间基准本机 Arch 虚拟计时器为 19.20 MHz（与 caihong 现值 `19200000` 一致），sheng 用 24 MHz——目标计时源仍属既有待确认项，本次不改。

## 对既有文档的更正

1. `backport-8gb-256gb.md` 表格写 caihong "无 owned_memory_size（走全 DDR 映射）"——**错误**。固定版 `board.toml` 第 89 行就是 `owned_memory_size = "0x200000000"`。最小改动是"把 8 GiB 改小"，不是"新增字段"。
2. "最小改动 = 换三个数"——**实测只需改末块**，但末块有两处（`last_lba` + `kPadDataLast`）。`first_lba` / `lba_bytes` 已正确。
3. "照抄 sheng 的固定窗口法，加 owned_memory_size（6 GiB）"——本机最大连续高块 5 GiB，**6 GiB 放不下**，基址也不能用 sheng 的小米地址。
4. `hardware.md` 的"固定末块 123,785,983"对应 `DirectUfsData.inc kPadDataLast`；`board.toml` 另写 `last_lba=123786234`。两个常量差 251 块，均已越界。

## 仍未解决（本次不动）

- `owned_memory_size` 的**精确值**：取决于 DarwinBoot / XNU 对 owned 与 outside 区间的消耗，需沿内存所有权链路追溯（RESUME.md "8 GB 内存与显示"项）。本次只给出上限 5 GiB。
- `data_gib=32` 与 README "282 GiB APFS Data" 对不上的问题，随上游 pin 住 commit 后单独核对。
- 时间基准（19.2 vs 24 MHz）与 DTB/DTBO 实选索引，仍是既有 open 项。

## 安全边界

只读采集，未 flash、未切槽、未改 GPT、未写 UFS。本页不含设备序列号、AVB 哈希或其他唯一标识。所有 LBA / 内存值来自本机实测，未沿用 breezeczz 仓库值。
