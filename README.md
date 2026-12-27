# caihong-macos-8gb

**一加平板 Pro · OPD2404 · SM8650 · 8 GB RAM + 256 GB UFS**

基于 [UniXNU-caihong](https://github.com/breezeczz/UniXNU-caihong/tree/d6e55af82d1837190fa1b8ce22e22ba328f6c66d) 的非官方 macOS 27.3 移植研究。目标是在保留系统完整性保护的前提下，判断这台小容量机型能否原生启动 macOS。

> [!WARNING]
> **当前没有可刷入的 macOS 镜像。** 完整 UEFI、XNU 入口和 macOS 桌面均未经本机验证。保留 Arch 和现有槽位，勿套用原版直连 UFS 布局。即使清空整盘，原版固定末端仍超出本机容量。

## 目前走到了哪里

| 证据 | 已完成 | 尚未证明 |
| --- | --- | --- |
| 真机 · V8–V18 | Arch 临时启动，定制 DTB、initrd、复制及隔离 SEC 片段验证，最终返回 Arch | 完整固件初始化。V21 仅有模拟及镜像生成记录 |
| [H1](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50577727179) / [H3](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50590228293) | 真实 XNU 预链接候选 142,770,176 字节，主机 FAT 回读、256 个压缩块比对通过 | 同一候选经目标 EFI 驱动交接、完整系统卷验证 |
| [H4](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50592067235) / H4B | 编译 4 MiB DEBUG UEFI，检查关键模块顺序。H4B 用合成文件测试读端 | DXE 真实调度、内核运行或首帧显示 |
| H5 / H6 | 核实 Arch 硬件信息，复算内存、双帧与磁盘边界 | 固件实际内存归属、兼容的 256 GB 存储方案与可恢复性 |
| [Stage 1 真机记录](docs/history.md) | v2 复位探针黑屏后自动重启回 Arch，v2 交互版持续黑屏，v4 停留在 fastboot 画面 | 缺少能唯一指向 DXE 的日志。复位来源、v4 停留原因、首帧和 XNU 交接均待证 |
| [8 GB 合并测试](docs/batch.md) | [首次全通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51626834558)用时 3 分 41 秒，20 项通过，含 5 组模拟和 6 组 UEFI 编译 | 编译成功不能证明真机执行、显示正常或系统可安装 |
| [启动进度与显示检查](docs/dxe.md) | [第二轮 23 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51689948067)，6 份固件逐项核对 50 项 DDR 范围，5 份探针都排在 SimpleFb 前 | 实际调度、冷复位来源和面板扫描参数待证 |
| [6 GiB 联合验证](docs/combined-8gb.md) | [第三轮 29 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51876853448)，两版配置生成的候选 ADT 均通过主机加载器测试。原版直连存储按预期被拒绝 | 8 GB 真机 XNU 交接、窗口外内存采纳量、实际显示和可用存储布局 |
| [菜单前显示检查](docs/early-gop.md) | [第四轮 33 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51877807068)，核对历史 DTB 和 Arch 回执，新增第七份 early-gop 离线固件 | 尚未实机显示三色标记，不能判定启动扫描参数和黑屏原因 |
| [菜单标记与 USB 检查](docs/menu-marker.md) | [第五轮 37 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51891154150)，8 份固件，96 个菜单模拟场景，6 个图形协议注册场景 | 真机显示、复位来源与 USB 通信仍待验证 |
| [菜单故障与黑屏证据](docs/round6-results.md) | [第六轮 42 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51894181264)，前八组 FD 摘要与第五轮相同；第九组在定时器报错时不执行菜单动作，54 个严格模拟场景通过 | 静默停计时仍可能阻塞；未确认 USB 提供者或早期实际行距，保持离线 |
| [静默定时器与启动路径](docs/round7-results.md) | [第七轮 47 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51895684976)，10 组离线固件，新增 54 个模拟场景。另在本地核对 8 条启动项登记路径及合成备份 | 无法防止底层计数器停滞。未证明真机已进入菜单，保持 Arch |
| [菜单前启动链与 BDS](docs/round8-results.md) | [第八轮 53 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51898732623)，10 组 FD 与第七轮相同；核实注册驱动还依赖 PCD，复现菜单前另一条未启动定时器等待 | 默认路径仍依赖计数器，未确定黑屏位置。厂商覆盖层只支持保留区范围，不能确定行距或格式 |
| [第八、九轮合并报告](docs/round9-results.md) | [第九轮 55 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51911461458)。十组 FV 的应用字节与模拟 LoadImage 请求相同，覆盖 13 个场景 | FV2、路径及变量服务仍是模拟，未执行应用；首卷无路径、BootOrder 写失败均可阻断请求 |
| [第十轮 · Arch 到 Windows 只读准备](docs/round10-results.md) | [61 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51914709939)。固定 Mu 路径与读取、两组主机对照、阶段包解码、PowerShell 自测和历史 v2 地址冲突审计 | 只有只读预检工具。未证明真实日志外送、黑屏强制返回或安全装载，不做设备启动 |
| [第十一轮 · v2 写序和回执边界](docs/round11-results.md) | [63 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51927007259)。区分文件偏移、声明地址和实际落点；回放 initrd 双驱动，检验回执截断、错号和 Windows 空字段 | 条件模型显示可能覆盖活指令或树头，非真机结论。未取得原始 GPT 和分区摘要；不试启 |
| [第十二轮 · BootShim 复制前检查](docs/round12-results.md) | [64 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51972205255)。原版在模拟器钩子处截停，候选按输入拒绝或只复制合成数据 | 没有标准启动入口或实机日志通道。未证明真实落点，未修复已发布的旧镜像 |
| [第十三轮 · 入口、回执和副本](docs/round13-results.md) | [67 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51973872427)。22 个入口场景、7 个 V18 回放、6 个 PowerShell 副本场景 | 未证明实机内存归属、硬挂日志、Windows 私人副本及故障恢复 |
| [第十四轮 · 固件复制与 H3 容量](docs/round14-results.md) | [71 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51974945615)。10 份新 FD 在模拟器内复制，141 个主机退出位置复核 | **NO-GO**。旧 16 MiB 路径装不下 H3 压缩卷。未执行固件和内核，未验证黑屏日志和恢复 |
| [第十五轮 · 压缩卷与早期日志](docs/round15-results.md) | [75 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51977165980)。主机驱动回读 256 个合成块，检查三组布局和日志插件 | 三种固定末端模型都覆盖模拟树。未用新 XNU 卷验证，黑屏日志仍缺独立接收路径 |
| [第十六轮 · 当次 XNU 驱动回读](docs/round16-results.md) | [macOS 实卷通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51981491713) · [Linux 77 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51980250087)。新内核经过压缩、驱动回读和重新提取，摘要一致 | 主机验证，未在平板执行。旧布局冲突、加载时段、故障日志和恢复仍待验证 |
| [第十七轮 · 段表与交接](docs/round17-results.md) | [macOS 10 段核对](https://github.com/1126188417/caihong-macos-8gb/actions/runs/52033304681) · [Linux 78 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/52033484488)。模拟高地址目标与低地址输入分离 | 低地址树仍有冲突，压缩卷不能按原始卷推断回收。UEFI 和 XNU 均暂缓试启 |
| [第十八轮 · 低地址和早期标记](docs/round18-results.md) | [81 项通过](https://github.com/1126188417/caihong-macos-8gb/actions/runs/52037059881)。72 种布局及 15 次探针对照 | 三份探针在树完好但区间重叠时仍能留标记。实机装载与故障恢复尚未验证 |

## 一次检查多个组合

打开 [Caihong 8GB - combined offline checks](https://github.com/1126188417/caihong-macos-8gb/actions/workflows/caihong-batch.yml)，选 **Run workflow → main → Run workflow**。在 Summary 查看失败项及首条错误。只需分享运行链接，或将报告中的失败项交给下一位协作者。无需连接平板。详见[组合、输入与验收标准](docs/batch.md)。

## 下一次从这里继续

**先读 [RESUME.md](RESUME.md)**。其中列出独立接手顺序、缺失输入、恢复条件和各项验收标准。旧版首页中的主机联测已由 H1/H3 部分完成，存储算术已在 H6 核对。下一轮优先解决能改变结论的证据缺口。

- [实验时间线](docs/history.md) · 从最初采集、V 系列真机回执到 H4B、T08、H5 和 H6。
- [构建索引](docs/builds.md) · 早期 20 次 Actions 的固定提交、失败记录、版本与产物摘要。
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

保留普通 UEFI 的离线研究。Stage 1 仍需区分启动进度、复位来源和显示初始化。保持离线验证，不做设备写入。Darwin/XNU 等待完整性保护及同一候选交接证据。完整桌面和设备写入暂停。现有数据排除了直接套用原模板的可能性，8 GB 硬件的最终可行性仍待验证。

公开仓库只保存代码、文档和脱敏数据。请勿提交设备备份、私人固件、设备唯一标识、令牌、原始日志、Apple 系统镜像或个人文件。
