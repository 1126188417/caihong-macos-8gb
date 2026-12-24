# caihong-macos-8gb

**一加平板 Pro · OPD2404 · SM8650 · 8 GB RAM + 256 GB UFS**

基于 [UniXNU-caihong](https://github.com/breezeczz/UniXNU-caihong/tree/d6e55af82d1837190fa1b8ce22e22ba328f6c66d) 的非官方 macOS 27.3 移植研究。2026-12-21 整理至 H6。目标是在保留系统完整性保护的前提下，判断这台小容量机型能否原生启动 macOS。

> [!WARNING]
> **当前没有可刷入的 macOS 镜像。** 完整 UEFI、XNU 入口和 macOS 桌面均未经本机验证。保留 Arch 和现有槽位，勿套用原版直连 UFS 布局。即使清空整盘，原版固定末端仍超出本机容量。

## 目前走到了哪里

| 证据 | 已完成 | 尚未证明 |
| --- | --- | --- |
| 真机 · V8–V18 | Arch 临时启动，定制 DTB、initrd、复制及隔离 SEC 片段验证，最终返回 Arch | 完整固件初始化。V21 仅有模拟及镜像生成记录 |
| [H1](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50577727179) / [H3](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50590228293) | 真实 XNU 预链接候选 142,770,176 字节，主机 FAT 回读、256 个压缩块比对通过 | 同一候选经目标 EFI 驱动交接、完整系统卷验证 |
| [H4](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50592067235) / H4B | 编译 4 MiB DEBUG UEFI，检查关键模块顺序。H4B 用合成文件测试读端 | DXE 真实调度、内核运行或首帧显示 |
| H5 / H6 | 核实 Arch 硬件信息，复算内存、双帧与磁盘边界 | 固件实际内存归属、兼容的 256 GB 存储方案与可恢复性 |
| Stage 1 真机（2026-12-24/25） | 纯 RAM `fastboot boot`：`boot-8gb-reset-probe-v2.img` 黑屏后自动重启回 B 槽 Arch，证明 UEFI 已进 DXE 且 `PadProbeResetDxe` 生效；`boot-8gb-interactive-v2.img` 一直黑屏 | 首帧显示路径（`SimpleFbDxe` / ABL 帧缓冲复用）、v4 头在 ABL 的拒载原因、同一候选的 XNU 交接 |

## 下一次从这里继续

**先读 [RESUME.md](RESUME.md)**。其中列出独立接手顺序、缺失输入、恢复条件和各项验收标准。旧版首页中的主机联测已由 H1/H3 部分完成，存储算术已在 H6 核对。下一轮优先解决能改变结论的证据缺口。

- [实验时间线](docs/history.md) · 从最初采集、V 系列真机回执到 H4B、T08、H5 和 H6。
- [构建索引](docs/builds.md) · 20 次 Actions 的固定提交、失败记录、版本与产物摘要。
- [硬件档案](docs/hardware.md) · 设备树、8 GB 内存、显示、SMMU、时钟和 256 GB 存储约束。
- [离线数据和复核方法](docs/evidence/README.md) · 包含脱敏输入、H6 数值结果、CI 元数据和独立复核脚本。
- [上游问题 #2](https://github.com/breezeczz/UniXNU-caihong/issues/2) · 可选信息来源。所有已知结论和本地复核所需的数据都保存在本仓库内。

## 不接平板也能复核

从仓库根目录使用 Python 3.10 或更高版本运行。只使用标准库，不联网，不需要 sudo、密钥、系统镜像或个人备份。

```bash
python3 -I -B tests/check_archive.py
```

三组检查应显示 `OK`。它们复核存档中的数字，不能判定设备适合启动。原始 H6 工程报告的 37 项测试与这里的三组复核分开计数。

## 项目决策

保留普通 UEFI 的离线研究。Stage 1 真机已确认 UEFI 进入 DXE，当前只追显示输出链，不做设备写入。Darwin/XNU 等待完整性保护及同一候选交接证据。完整桌面和设备写入暂停。现有数据排除了直接套用原模板的可能性，8 GB 硬件的最终可行性仍待验证。

公开仓库只保存代码、文档和脱敏数据。请勿提交设备备份、私人固件、设备唯一标识、令牌、原始日志、Apple 系统镜像或个人文件。
