# XNU 窗口外内存消费 · 已实现并真机验证

日期：2026-12-25。读 caihong 的 XNU / DarwinBoot 补丁后确认：**"窗口外低 bank 内存交 XNU 采纳"在 caihong 上已经实现并真机验证，不是 open 项，也不需要从 sheng 移植。**

## 结论

8 GB 机的内存所有权不需要新机制。caihong 已有自己的完整实现（16 GB 机真机跑通），8 GB 机只是把 `owned_memory_size` 从 8 GiB 改成 6 GiB，低 1.4 GiB 会走同一"outside 采纳"路径。

## 证据链

| 证据 | 位置 | 内容 |
| --- | --- | --- |
| XNU outside 虚拟范围 | `patches/xnu/opd2404-outside-ram-virtual-range.patch` | 把"高 14 GiB 跨度之外"的低可用 DDR 放在 XNU 镜像下方、32 MiB 边界；`DarwinBoot's exclusion map and the per-page probe still control adoption` |
| XNU 主 aperture | `patches/xnu/opd2404-main-ram-aperture.patch` | 高 DDR aperture 放进保留的低内核 VA |
| DarwinBoot 对齐 | `firmware/patches/darwinboot-opd2404-ram-aperture.patch` | `DarwinOutsideRanges(..., SIZE_16KB, SIZE_16KB, ...)`，并保留高 DDR 前缀在 primary aperture |
| 真机回执 | `porting.toml` memory 区 | `XNU adopts all 32490 eligible low pages with zero refusals and reports 15386443776 usable bytes`；`XNU received ... 532316160 bytes from lower banks` |

## 关键代码事实

- `DarwinBoot` 的 `DarwinOutsideRanges` 原本按 64 KiB 对齐、1 MiB 起算；caihong 补丁改成 **16 KiB 对齐、16 KiB 起算**（`SIZE_16KB, SIZE_16KB`），与 16 KiB 页对齐。
- 窗口（`owned_memory_size`）是主 aperture；窗口外 free run 走 `darwinboot-memory-outside` 表，XNU 通过 outside 虚拟范围（`arm_vm_outside_va`）采纳。
- `scripts/build_pad_storage_payload.py:1059` 在直连 UFS 构建里强制 `owned_memory_excluded_ranges=64, owned_memory_outside_ranges=64`——即工作构建本就带 excluded 表和 outside 表，静态 `board.toml` 没写 excluded 而已。

## 对 8 GB 机意味着什么

| 项 | 16 GB 机（已验证） | 8 GB 机（待算/待验） |
| --- | --- | --- |
| primary 窗口跨度 | 14 GiB 高 bank | **6 GiB**（0x880000000–0x9ffffffff） |
| `owned_memory_size` | 8 GiB | **6 GiB**（0x180000000） |
| 低 bank outside 采纳 | 532 MB，32490 页，0 拒绝 | 1.4 GiB（13 段散碎），同机制 |
| 机制 | 全部现成 | 无需新机制 |

唯一真正要算的是 8 GB 机的窗口数值（前文 [owned-memory-8gb.md](owned-memory-8gb.md) 已定 6 GiB）+ 真机验证一次。**机制侧已经全部做完，没有需要"借鉴"或"移植"的东西了。**

## 仍未定 / 真机待验

- 8 GB 机 6 GiB 窗口 + 1.4 GiB outside 是否够 macOS 27.3 桌面跑起来：16 GB 机证据里"端到端 wired 内存 4.26/4.37 GiB"落在 6 GiB 内，但"stock 对照 10.34 GiB"会超——**容量而非机制**是 8 GB 机真正的风险点。
- 16 GB 机曾遇到的"高 bank 前缀距低 bank 过远超出 outside-aperture 限制"问题（porting.toml memory findings），8 GB 机的低 bank（<4 GiB）与高 bank（34–40 GiB）相距 30 GiB，需真机确认 `arm_vm_outside_va` 的摆放是否仍够（该约束已由 `opd2404-outside-ram-virtual-range.patch` 的 32 MiB 边界 + TWIG 取整缓解）。

## 安全边界

纯源码 + 本机只读。未 flash / 切槽 / 改 GPT。
