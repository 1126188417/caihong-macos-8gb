# 8 GB + 256 GB 移植路径复盘（path 2 · backport 路线）

日期：2026-12-25。设备：一加平板 Pro（OPD2404 / caihong / SM8650），8 GB + 256 GB，B 槽 Arch。
输入全部来自公开仓库（breezeczz/UniXNU-caihong、UniXNU/UniXNU-sheng、yzddmr6/onepluspad-2pro-macos、lenzhang/UniXNU-xiaomipad8pro），非本机实测。本页只回答一件事：**8 GB 和 256 GB 这两个障碍，有哪些现成先例可以 backport，最小改动集是什么。**

## 结论摘要

1. **8 GB 内存和 256 GB 存储各自都有公开先例，不是空白**；唯独"8 GB + 256 GB 的 caihong"这一组合没有公开真机验收记录。
2. **存储侧真正的坎不是数据量**：breezeczz 的 `board.toml` 里 `data_gib = 32`（不是 README 说的 282 GiB）。写死的是 `[userdata]` 的三个 LBA 值——那是 512 GB 机的分区几何，末端约 472 GiB，在 256 GB 机上越界。最小改动 = 换三个数。
3. **内存侧 breezeczz 是按 16 GB 调死的**：`vm_compression_limit=524288`（8 GiB 压缩池，比 8 GB 整机还大）+ DTS 8 GiB 窗口 @ 0xA00000000。要 backport sheng 的"固定窗口"法：加 `owned_memory_size`（6 GiB）+ 降压缩池。

## 先例（三处，均为公开仓库）

| 仓库 | SoC | 8 GB | 256 GB | 真机验收 |
|---|---|---|---|---|
| UniXNU/UniXNU-sheng（小米平板 6S Pro） | SM8550 | ✅ 出 `boot-8gb.img`，`--ram 8gb` 是默认 | 未明确 | 8 GB 为"设计兼容"，**未确认 8 GB 真机 boot 记录** |
| yzddmr6/onepluspad-2pro-macos（一加平板 2 Pro） | SM8750 | ❌ 明确 "not yet"，要 12/16 GB | ✅ `--disk-gib 256` 参数化 | 256 GB 真机跑通 |
| lenzhang/UniXNU-xiaomipad8pro（小米平板 8 Pro） | SM8750 | "预计可用，未真机验证" | 未明确 | 16/24 GB 参考机 |

⚠️ 三者 SoC 都不是 SM8650，DPU/Adreno/UFS 驱动不能照搬。**backport 的是技术，不是仓库本身。**

## 精确差异（board.toml / dts）

| 项 | breezeczz caihong（16 GB 调死） | sheng（8 GB 安全） |
|---|---|---|
| `[userdata]` first_lba / last_lba / lba_bytes | 3769068 / 123786234 / 4096（末端 ≈ 472 GiB，越界） | 各机不同 |
| `[payload.runtime] data_gib` | 32（待确认，见未知项） | 参数化 `data_size_gib`（默认 210） |
| `owned_memory_size` | 无（走全 DDR 映射） | `0x180000000`（6 GiB 固定窗口，8/12/16 通吃） |
| `vm_compression_limit` | `524288`（×16 KiB = 8 GiB） | `163840`（×16 KiB = 2.5 GiB） |
| DTS memory 节点 | 8 GiB @ 0xA00000000 | 2 GiB @ 0x80000000 |

## 最小改动集

1. **存储**：读本机（256 GB）真实 GPT，替换 `[userdata]` 三个值。`first_lba = start`，`last_lba = start + size - 1`，`lba_bytes` 用真实逻辑块大小。
2. **内存**：给 caihong 加 `owned_memory_size`（照抄 sheng 的字段形态，值须按本机内存图定）+ `owned_memory_excluded_ranges` / `outside` 列表；`vm_compression_limit` 从 524288 降到 163840 量级；DTS `memory@a00000000` 窗口按 8 GB 机真实 RAM 区间改。

## 待办（需真机，家里做）

```bash
# 1) 读本机 GPT（UFS 通常显示为 sda，但分区号可能不是 sda14，先确认）
lsblk -o NAME,SIZE,PARTLABEL          # 或 sgdisk --print /dev/sda
cat /sys/block/sda/sda14/start 2>/dev/null
cat /sys/block/sda/sda14/size  2>/dev/null
cat /sys/block/sda/queue/logical_block_size

# 2) 读 8 GB 机真实内存图
cat /proc/iomem | grep -i "System RAM"
```

拿到 GPT 三值和 RAM 区间后，`first_lba/last_lba/lba_bytes` 与 `owned_memory_size` 才能定。

## 未知项 / 待确认

- `data_gib=32` 与 README "282 GiB APFS Data" 对不上：是 seed 大小 vs 扩满后的卷大小，还是 main 分支版本漂移？需 pin 住实际基于的 commit 后核对。
- sheng 的 8 GB 是"出了 SKU + 设计兼容"，未确认 8 GB 真机 boot；backport 前这条要自己确认。
- 固定窗口基址不能照抄 sheng（那是小米 6S Pro 的地址），必须基于 caihong 8 GB 机的真实 `/proc/iomem`。

## 安全边界

- 只用 `fastboot boot`，不 flash、不切槽、不改 GPT。
- 所有 LBA / 内存值必须从本机实测，不沿用 breezeczz 仓库值。
