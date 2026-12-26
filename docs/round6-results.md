# Caihong 8 GB · 第六轮离线联合验证

[仓库](https://github.com/1126188417/caihong-macos-8gb) · [第五轮基准 baeeced](https://github.com/1126188417/caihong-macos-8gb/commit/baeeced2d25f58e0683974e63c5374b697208b11) · [本轮代码](https://github.com/1126188417/caihong-macos-8gb/commit/648313856d6957303fac95e6913772e249df5f22) · [Actions 51894181264](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51894181264)

**判断：仅保留离线候选。** 定时器服务明确返回错误时，候选可退出菜单而不执行菜单动作。若定时器报告成功却不再发出事件，仍可能一直等待。没有能在黑屏时独立确认本机启动位置的新信号。不能将 Arch 的 12032 B 行距写回早期固件。

## 1. 验证记录

受测 SHA：`648313856d6957303fac95e6913772e249df5f22`。在 `ci/caihong-batch` 通过路径过滤自动触发；没有手动重复启动。构建使用同一个临时工作区、工具链和 BaseTools。只编译审计 UEFI FD，不打包启动镜像，不构建 XNU，不接触平板分区、寄存器、备份或任何启动槽。

**2026-12-26 · 首次运行成功，batch 作业 4 分 50 秒，42 PASS / 0 FAIL / 0 SKIP**（含准备步骤）。逐行核对运行日志与 JSON，并下载[第五轮报告](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51891154150)比较：原 37 个名称全部保留。新增 `timer faults`、`USB dependencies`、`frame bounds`、`menu-guard`、`protocol inventory`。`UFS rejection` 仍表示**正确拒绝**不兼容布局，6 GiB 窗口仍是离线候选。

| 核验对象 | 结果（摘要为 SHA-256） |
| --- | --- |
| 第五轮八组 FD | interactive、reset、watch、display、keep、alpha、early-gop、menu-marker 与上轮逐个比较，完整摘要全部相同 |
| 新增 menu-guard FD | `4393975ba69c358734fed820f623387ef31da54e19ff0ac5e028aa8675a0a9d7` |
| menu-marker → menu-guard 应用 PE | `60bea31a1367d39f9e64fdd9c8f27b6191fce8b3f72fc0b91b2a7026f14d5040` → `db784ed12e3b4e13c263f2081ad88effd884202ec916253715e287905fa52f44` |
| 两组完整 DXE APRIORI 原始列表 | 同为 `dc3d630aab9ae86855788330e3268cfe8e257e1738aa5f282a041e02ab2a09cd`，不代表实际调度 |
| 三个控制 PE | 位置从 0 起，完整摘要逐个相等。索引及摘要前 12 位：Timer 8 `d08bb3facf97`、Probe 9 `5c1c670d4aec`、SimpleFb 11 `ccbac8908f8f` |
| 9 个解压内层 FV | PadUsbLogDxe 缺席，USB Device GUID 命中文件数均为 0；全部在 DXE Core 找到 Logger GUID，均有 AdvancedLogDxe 菜单插件。Logger GUID 命中文件数 interactive 为 2，其他各 3。仅检索内层文件字节，不能排除动态安装 |

[唯一产物 caihong-offline-report](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51894181264/artifacts/17891122992) 保留 14 天。已下载、校验 ZIP 与 GitHub 发布的摘要相同：`1ac5b66c8b658ff93e7d7e1204f549cf1e549d11a3558466177726eb4cf15db3`，5745 B。仅含脱敏 `batch-report.json`（33113 B，`a5e1ba2458be57e98d819eb06a89a9f80bce0054b860b1181bb5d8fb0900f4a4`）。`hardware_tested`、`android_image_built`、`xnu_built` 均为 false。没有发布固件或原始日志。

## 2. 定时器失败：为何不能直接返回默认项

固定版本 [UniXNU 429d337](https://github.com/UniXNU/UniXNU/tree/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg)。以下行号均指上游未插桩的源文件。

- [Menu.c:157–247](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Menu.c#L157-L247)：创建失败返回默认索引，启动结果未检查；等待失败跳出后返回当前索引。无输入、定时器未启动时，等待未必会返回。若已经移动高亮，等待报错也可能选中非默认项。
- [Main.c:123–157](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Main.c#L123-L157)：原版立即访问 `Config.Entries[Index]`，随后可能进入工具或 `UniXNUBootEntry`。旧实验配置只有 reset 和 tools，默认是冷复位，不能验证 XNU。[工具子菜单](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Menu.c#L368-L402) 使用另一份配置和 `Plugins[Selected-1]`，单改主菜单还不够。
- [候选变换](https://github.com/1126188417/caihong-macos-8gb/blob/648313856d6957303fac95e6913772e249df5f22/tools/batch/menu_guard.py)：只在临时副本使用 `EntryCount` 作为无效索引。创建失败不关闭；启动失败只关闭一次，不进等待；等待失败取消定时器并关闭一次。主菜单在解引用前返回 `EFI_ABORTED`，工具菜单先恢复提示、释放资源，再向主调传播错误。不添加复位，不修改已成功启动的独立探针。关闭和取消服务自身失败不在本次保证内。
- [应用入口:39–49](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Application/UniXNU/UniXNU.c#L39-L49) 将错误返回固件。BDS 仍可尝试其他选项，**返回应用外不等于停机、回 Arch 或保证不复位**。历史菜单 60 秒、独立探针 90 秒，起点不同，输入也可取消倒计时。

### 如何复核主机证据

[主机模拟](https://github.com/1126188417/caihong-macos-8gb/blob/648313856d6957303fac95e6913772e249df5f22/tools/batch/menu_host.c) 保留原 96 例，其中旧模拟器会对未启动的等待主动报错，仅作历史对照。另用严格负对照，原版第一次非法等待必须直接退出进程（86）；普通断言失败、编译失败或超时均不算命中。候选出现相同调用会使该项失败。每次执行菜单程序限时 10 秒。

候选 54 例：图形、文本、无显示 × 模拟 12/36 秒 × 正常、创建失败、启动失败、等待失败、按键、GOP 丢失、错误行距、Blt 失败、移动高亮后等待失败。比较真实菜单循环、填色片段和两处索引保护，输入、时钟与 GOP 均为模拟；没有执行完整 BDS。保留 6 个注册场景、17 个 GOP 场景，包括过短或过长缓冲区、格式错误、协议缺失及三处 Blt 注错。另在本地隔离环境注入构建异常核实源码恢复，注入独立步骤失败核实其余步骤仍能通过、下游标 SKIP；这些负对照不计作 CI 失败。

## 3. 黑屏与 USB：声明不等于提供

固定源码：[板级 d6e55af](https://github.com/breezeczz/UniXNU-caihong/tree/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg)（下称板包） · [Mu-Silicium fb4efb3](https://github.com/Project-Silicium/Mu-Silicium/tree/fb4efb37b4ac289ce83ad94c7acb73defb87955c) · [Common/Mu gitlink 对应 mu_plus 566cf5c](https://github.com/microsoft/mu_plus/tree/566cf5c8c2c8adf8e1a337ced1d147bc6246856f/AdvLoggerPkg)。

| 对象 | 声明、消费者、安装或收录位置 | 证据边界 |
| --- | --- | --- |
| USB Device `d9d9ce48-44b8-4f49-8e3e-2a3b927dc6c1` | [QcomPkg.dec:73](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Qualcomm/QcomPkg/QcomPkg.dec#L73)，`Include/Protocol/EFIUsbDevice.h:38` 仅 extern。板包 `PadUsbLogDxe.c:190` 调用 LocateProtocol | 未在所查 Mu 芯片源码定位安装点；其他启动阶段或动态提供者 UNKNOWN |
| Advanced Logger `434f695c-ef26-4a12-9eba-ddef0097497c` | `AdvLoggerPkg.dec:80`，板包 `caihong.dsc:145–151` 选择 DXE Core 库；[DxeCore/AdvancedLoggerLib.c:480–490](https://github.com/microsoft/mu_plus/blob/566cf5c8c2c8adf8e1a337ced1d147bc6246856f/AdvLoggerPkg/Library/AdvancedLoggerLib/DxeCore/AdvancedLoggerLib.c#L480-L490) 有条件安装，失败不致命；`AdvancedLoggerAccessLib.c:509,547` 消费 | 可定位安装代码，不保证真机安装成功或已有日志，运行时 UNKNOWN |
| PadUsbLogDxe `f86fd647-df69-478a-a487-f8460245a673` | [驱动目录](https://github.com/breezeczz/UniXNU-caihong/tree/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadUsbLogDxe) 里 INF:24–27 要求上述两个协议同时满足。`caihong.dsc:45,176–178`、`caihong.fdf:131–133` 均受 `PAD_PROBE_USB_LOG` 控制，默认 0 | 仅消费。C:73–85、137、156–178、190–203 涉及日志快照、传输与请求 PSCI 复位，本轮未开启 |
| AdvancedLogDxe 菜单插件 | `caihong.fdf:127`；UniXNU `Driver/AdvancedLogDxe/AdvancedLogDxe.inf:48–52` 消费 Logger，`.c:614–619` 安装的是菜单插件协议 | 显示二维码，不是 USB Device 提供者，黑屏时不构成独立观测 |

未来只有先证明设备模式控制器、协议提供者、安装时序和连接状态，才值得单独评估固定阶段编号。只允许固定长度、白名单编号、限时退出、错误清理，不采集日志、地址或标识，不请求复位。若提供者晚于故障点，静默没有定位价值。Windows 枚举和接收均为 UNKNOWN。

## 4. 行距与双帧边界

[SimpleFb.c:93–109,169–182](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/Drivers/SimpleFbDxe/SimpleFb.c#L93) 查内存描述符，按宽度设置 PixelsPerScanLine。板包 `caihong.dsc:112–114` 给出 3000 × 2120、32 bpp，`Library/MemoryMapLib/MemoryMapLib.c:32,55,57` 给出显示及相邻保留区。对照 [PadDpuScanout.inc:5–9,1224–1230,2792](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/package/PadDpuScanout.inc#L5)：第二帧为 RGB888，不是另一份 32 bpp GOP。

以下地址均为字节，区间 `[起点, 末端)`；最后可见像素之后的地址为 `起点 + (高度−1) × 行距 + 宽度 × 每像素字节数`。显示保留区 `[0xd5100000, 0xd7c00000)`。

| 场景 | 行距 B | 整帧占用 B | 分配区间 | 可见末端（不含） |
| --- | ---: | ---: | --- | --- |
| GOP BGRX | 12000 | 25440000 | `[0xd5100000, 0xd6942f00)` | `0xd6942f00` |
| 仅替换为 Arch 行距的反例 | 12032 | 25507840 | `[0xd5100000, 0xd6953800)` | `0xd69537e0` |
| 固定 DPU 尾帧 RGB888 | 9024 | 19130880 | `[0xd6944000, 0xd7b82a00)` | `0xd7b829e8` |

两帧起点相距 25444352 B，原先空 4352 B。增加的 **67840 B** 是整帧差值；减去空隙才是 **63488 B** 的分配区重叠。按可见末端量到尾帧起点则是 63456 B，另有末行填充 32 B。尾帧后仍余 513536 B，不能抵消中间的重叠。两种首帧和尾帧均不与 `PadReserved10` `[0xd4e23000,0xd5100000)`、`PadReserved09` `[0xd8000000,0xd8800000)` 相交；中间原 `PadRam06` 已从 8 GB 覆盖表移除，不据此判空闲。

[历史 DTB 和 Arch 回执](https://github.com/1126188417/caihong-macos-8gb/blob/baeeced2d25f58e0683974e63c5374b697208b11/docs/early-gop.md)：历史 DTB 命中面板而未命中 simplefb、splash 或该基址；Arch 实时 root/chosen 直接子节点未见 simplefb，fb0 为 12032 B。两者都不能排除更早的引导器修订或独立扫描路径。没有改动 GOP 几何、标记门槛和系统完整性验证。

## 5. 下一项行动

只做一次**同机型 8 GB、同版本原厂引导器交接后 FDT 的脱敏字段对照**。需要来源阶段和版本、`#address-cells/#size-cells`、显示节点 `compatible/status/reg/width/height/stride/format`、所指 `memory-region` 与 `/reserved-memory` 对应 `reg`（必要时 `ranges`）。若节点缺失，记录缺失，不猜测；不要上传整份固件、私人备份、命令行或序列号。暂无可靠黑屏观测和恢复闭环，保持离线，不做临时启动。完整 UEFI、XNU 入口和桌面仍未经本机证明。
