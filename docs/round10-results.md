# Caihong 8 GB + 256 GB · 第十轮独立复核交付

2026-12-26｜一加平板 Pro OPD2404、SM8650｜Arch → Windows 只读准备

**放行建议：仅进入 Windows 只读预检。先独立复核本报告并转存私人数据。现在不启动任何候选，不将此结论理解为可刷写、可恢复或可安装。** 机主允许未来放弃 Arch，但本轮没有重启、切槽、刷写、修改分区或启动配置，未对设备执行 adb/fastboot，未启动固件、未上传私人文件。

| 审查项目 | 本轮结论 |
| --- | --- |
| 仓库与分支 | [1126188417/caihong-macos-8gb](https://github.com/1126188417/caihong-macos-8gb)；基线 [5f6d37a](https://github.com/1126188417/caihong-macos-8gb/commit/5f6d37a20831258ed2980cee990d9d78c349f66b)。先推 `ci/caihong-batch`，实测代码 [`eae214857405643576da3411226db1afa8310c3d`](https://github.com/1126188417/caihong-macos-8gb/commit/eae214857405643576da3411226db1afa8310c3d)。文档在验证后单独提交，目标 `main` 与测试分支同步。 |
| [Actions 51914709939](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51914709939) | 一次 push，首次通过，batch 8 分 34 秒；**61 PASS / 0 FAIL / 0 SKIP**，含准备步骤。十份 FD 与第九轮的完整摘要逐组相同。 |
| 诊断候选 | **设备启动包 BLOCKED**。只有私有目录内的 `RAM-review-only.json` 审查设计，SHA-256 `3cca2dc282d5050b86e7ee86f5eafd1f26dbce3c5d4a51800ea4dbb8380803c4`，不是镜像。可执行的诊断工作限主机模拟、历史包回读、Windows 只读检查。 |
| 真机缺口 | 旧 v2 头声明的 DTB 完全落入 initrd，实际落点未测；缺独立早期接收器，缺从挂死状态可靠重返 bootloader 的实测。不能用 OKAY、黑屏或耗时判定到达 SEC。 |
| 本机档案 | `~/caihong-r10-private/` 权限 0700，清单 84 份文件共 51,927,936 B；`~/caihong-r10-private.zip` 19,850,763 B，权限 0600，配套 `.sha256`。**还没有本轮离机副本**，同盘 ZIP 不能防丢盘。旧 18 分区 ZIP 另存，不在新包中。 |
| 下一步 | 不接平板，先在 Windows 核对两份私人存档和个人数据副本，再对只读脚本做 `-SelfTest`。实际查询须经机主及复核者另行确认。任一身份、恢复、日志证据不满足即停。 |

## 1. 证据范围及复核方法

**本轮亲自执行**：当前 Arch 被动快照、备份及公开文件校验、固定源主机编译、PowerShell 解析和模拟进程测试、历史四个包的独立解析、Actions 编译与日志和产物比对。未读取物理内存或直接访问寄存器。**以下不是本轮实机结果**：V8、V18、Stage 1 画面、A 槽状态、旧 H3 内核候选运行历史。本文不把源码推演、合成输入、编译通过或主机请求记成目标执行。

下载并验证[唯一 CI 产物](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51914709939/artifacts/17899696013)的目录、CRC 和摘要：ZIP 9865 B，SHA-256 `e955d1853e6b690403940c95f8fc1a9b3f78424f29f3aab7d803acedf732ee27`。仅有脱敏 `batch-report.json`，96761 B，SHA-256 `fbb9917d795c72b5a97fe6297c6ed0cdcbf39a7d7df551167c0e2dfbca9a4d2f`，保留 14 天。对照[第九轮](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51911461458)，55 个旧名称无缺失，输入锁和十组旧审计字段逐个相同。另增 `Mu FV original`、`Mu FV candidate`、`Mu routes vs FV`、`stage records`、`RAM review`、`Windows parser`。`hardware_tested`、`android_image_built`、`xnu_built` 均为 false。**CI 行数不包括权限不足的本机任务**。

相同工具链、源码和 BaseTools 只准备一次；独立主机程序在不同目录并行，十组固件逐组隔离。归档中的 `supplement/round9-evidence.zip` 与 `round10-evidence.zip` 留存本地证据。恢复工作时先比对两个分支及运行 ID，不重复触发。

## 2. Arch 本机基线与备份

- 实时树匹配 `oneplus,caihong`、`qcom,sm8650`，AArch64 `7.3.0-g65fe223c56b8`，可见 7,354,416 KiB。当前 `/run/caihong/boot-slot` 报 B，根 `/dev/sda14`、ext4；启动参数里没有可独立确认槽位的字段。这不是本轮 bootloader 查询。采集前文件系统可用 187,847,954,432 B。
- 保存内核配置、命令行、包版本、挂载表、已加载模块、模块和固件清单、设备树属性、驱动与 IOMMU 链接、显示、时钟、看门狗、USB、控制台和日志。863 个软件包；`linux-caihong 7.3.0.g65fe223c56b8-1`、`caihong-platform 0.1796305908.gd94a598-1`。保留[内核对应 DTS](https://github.com/Osilvfe/linux/blob/65fe223c56b8c346bc9d0837f0c4a1a0781fc9ea/arch/arm64/boot/dts/qcom/sm8650-oneplus-caihong.dts)，Git blob 复核一致；不能仅凭它反推早期设备树。
- 运行树按属性存档并用 `dtc -I fs` 重建 148411 B DTB，属性文件读取错误数 0。**不是原始 FDT**。13 个非空 RAM 段、32 个固定保留段与仓库快照相同，RAM 合计 7,794,728,960 B、上界 `0xa00000000`，最大连续段 5 GiB。CMA 总量 98,304 KiB，不等于单个历史 Gunyah CMA。日志中架构计时器 19.20 MHz，当前 `arch_sys_counter`；不据此改写 XNU 参数。31 个 IOMMU 组，见 SMMU、MDSS、DSI 绑定，不等于 UEFI 已接管。
- 当前和上一次内核日志分别采到 1621、1028 条带单调时间的行；另保留可检索的前四次，共六次启动记录及当前 dmesg。只保留系统实际留存的片段，早期消息可能已滚动。原始参数和日志可能带唯一标识，仅存在私人档案。
- **未取得/权限受限**：`/sys/firmware/fdt` 原始字节、有效 `/proc/iomem` 地址（掩码）、debugfs memblock、时钟/复位汇总、串口详细状态、pstore 目录列表及受限模块参数。未以管理员身份读取块设备。原始 GPT 主备扇区与当前启动分区逐字节 SHA-256 未核实，不能宣布“当前分区未变化”。没有据此覆盖旧备份或补制新的分区镜像。

### UFS 和恢复介质

按当前 sysfs 及 udev 缓存逐项导出 `baseline/ufs-tables.json`，核对 139 条分区范围、类型、标签及挂载关系。读的是内核分区视图，不是可直接恢复的 GPT 二进制。逻辑/物理块均为 4096 B；sysfs 的 start/size 按 512 B 单位转换，检查整除、单元边界和分区互不交叠。

| 当前节点 | 容量 B | 分区数 |
| --- | ---: | ---: |
| sda | 251108786176 | 14 |
| sdb | 8388608 | 6 |
| sdc | 8388608 | 6 |
| sdd | 33554432 | 8 |
| sde | 4152360960 | 91 |
| sdf | 599785472 | 14 |

旧 ZIP SHA-256 与机主指定值一致。19 个唯一成员均完整读取，18 个镜像各自的摘要都能在包内 JSON 找到，标签和容量与当前内核视图相符。**仅证明旧包内部与几何匹配，不是本轮实时分区内容核验。** 备份包括双槽 uefi、boot、dtbo、vendor_boot、recovery、init_boot、vbmeta、vbmeta_system、vbmeta_vendor；不含整盘、完整原厂系统、个人数据或完整 bootloader 恢复链。

独立下载[公开 Arch 参考文件](https://github.com/1126188417/caihong-linux-rootfs/releases/tag/v2026.12) `caihong-boot-userdata-7.3.0-g65fe223c56b8.img`，本机私有副本 `arch-release.img`（46,206,976 B，SHA-256 `11a3256ac5846bc0c8cbf7be4c49b7e49dd31805f90ac655d8a8550b052c8aa8`）。与已安装软件包中的一份文件完全一致，且等于旧 ZIP 内 `boot_b.img` 的同长度前缀，不等于整分区。无法证明它就是 V8 当时使用的同一份文件。它依赖 `root=PARTLABEL=userdata` 且以 `rw` 挂载，**不是无写入恢复盘，不做临时启动；放弃 userdata 后它不能独立恢复 Arch**。公开根文件系统分卷不等于已恢复验证过的备份。

### 记录留存与硬件观察边界

- `CONFIG_PSTORE=y`、`PSTORE_RAM=m`，ramoops 模块可见；PSTORE_CONSOLE、PMSG、FTRACE、BLK 未启用。运行树没有找到 ramoops 专用节点，未见其平台设备绑定；backend 参数显示 `(null)`，不能据此单独断言无后端。pstore 已挂载，目录权限不足，不能报“零条”。systemd 归档目录可读且本次为 0 项，服务 inactive、ConditionResult=no。配置显示注释默认 `Storage=external` / `Unlink=yes`，无显式覆盖；若实际运行可能归档后删除源记录，不保证复位后一直留在 sysfs。未触发服务或清理记录。
- `USB_DWC3`、`USB_CONFIGFS` 已配置，Linux 有一个 UDC、当时为 `not attached`，数据角色 device。`SERIAL_QCOM_GENI` 已配置且有相关驱动链接，当前控制台见 tty0，未确认可用的外接调试口。watchdog0 有 WDT 驱动关联；启用、到期、复位来源和返回 bootloader 均未知。没有可靠的复位原因回执。
- 本轮复跑 `vendor_display.py`：base4 的 display_memory 有引用但没有可报告范围；叠加 2/6/10/14 均新增相同 splash `[0xd5100000,0xd7c00000)`，无解析失败，实际选择未知。当前 Arch 运行树没找到 simple-framebuffer，面板匹配 `csot,ppc100hb1-1`，fb0 为 3000×2120、32 bpp、12032 B/行。历史 DTB、Arch 树和启动时扫描不是同一时点；实际早期格式与行距 **UNKNOWN**。未把 12000 改成 12032；此改动会多占 67840 B，减 4352 B 间隙仍覆盖尾帧 63488 B。

## 3. 从 FV 到模拟 LoadImage：与第九轮的差别

沿用第九轮原测试，不替换其断言。新增[隔离宿主构建](https://github.com/1126188417/caihong-macos-8gb/blob/eae214857405643576da3411226db1afa8310c3d/tools/batch/mu_route.py)、[服务边界](https://github.com/1126188417/caihong-macos-8gb/blob/eae214857405643576da3411226db1afa8310c3d/tools/batch/fv_host.inc)与[反例](https://github.com/1126188417/caihong-macos-8gb/blob/eae214857405643576da3411226db1afa8310c3d/tools/batch/fv_cases.inc)。固定 [UniXNU 429d337](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Driver/UniXNUDxe/UniXNUDxe.c#L39-L236)、Mu-Silicium `fb4efb37b4ac289ce83ad94c7acb73defb87955c`、Mu Basecore `64f478939955e45faa632c160ae2a75a5ff7ef7f`。逐文件校验，提取真实 [BmIsFvFilePath、BmAdjustFvFilePath](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiBootManagerLib/BmBoot.c#L174-L299)、[只扩展一次的 FV 分支](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiBootManagerLib/BmBoot.c#L1822-L1831)、[GetFileBufferByFilePath 的 FV2 分支](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdePkg/Library/DxeServicesLib/DxeServicesLib.c#L605-L716)及清理段。文件系统、网络和 LoadFile 等其他分支不在范围。`LocateDevicePath`、句柄、文件协议、变量、控制器和 `LoadImage` 仍是替身。内存中读回，未执行 ARM64 镜像。

| 反例或观察 | 主机结果及边界 |
| --- | --- |
| 注册时首卷有文件却无路径，第二卷可用 | 原版直接停止；候选在自身卷和枚举时都要求有路径才接受，转向第二卷后发出模拟请求。两卷都不可用时仍停止。只改宿主源码副本，**没有打入固件**。 |
| 注册后路径过期 | 普通 media 卷前缀失效不会触发 MEMMAP 修复；合成 MEMMAP + 文件节点可在模拟协议下重新定位。有效前缀仍不证明文件存在。 |
| 前缀可解析但文件消失，或重定位后文件缺失 | 两种都未发出目标请求；不能把定位到卷当成读取成功。修复候选只处理注册阶段，不承诺加载阶段自动换卷。 |
| 读 PE32 section、退回 ReadFile、两者都报错 | 正常一次 section 读取；注错后有一次原始文件读取；两者均失败时无请求。回退的模拟后端给出 PE 数据，真实 FFS 原始数据是否有同样布局待证。 |
| 文件 GUID 变化、驱动子系统、BootOrder 写失败 | 保留第九轮拒绝路径。第二次写失败可留下孤立 Boot####，在同一存储重试可产生内容重复的下一编号；不代表重启后持久化。 |

两种实现各 21 例，十个内层 FV 共 **420 次场景检查**，只有 4 种不同应用 PE。直接路径回传的第一份缓冲区逐字节等于对应 FV 的 PE；对照 `results.<配置>.details.audit.mu_routes` 和 `menu_pe`。不是 420 次实机启动。另在本机隔离环境使用 GCC 未定义行为检查跑过两版。

**菜单前等待**：提取 [BdsReadKeys/BdsWait](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/BdsDxe/BdsEntry.c#L229-L365)。正常延迟输入路径请求三次 Stall；热键分支未启动等待、默认 Stall 入口、非延迟输入 ReadKeyStroke 入口分别用特定退出码 87、88、89 截获，不伪造 EFI 成功。它们说明依赖边界，不是测到本机真的卡死。等待事件未送达、服务不返回、持续输入和计数器停滞是不同问题。CoreStall 经 Metronome / ArmArchTimerLib 与 TimerDxe 使用同一计数器；若计数器不前进，菜单轮询、BDS Stall 和基于该计时链的复位都不能作为独立保险。热键事件还取决于支持位，不是默认路径的唯一解释。

## 4. RAM 审查和启动包停止条件

本次未生成新的设备启动镜像。只取回[历史 Stage 1 批次](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51623081461)的公开 ZIP（SHA-256 `2cdb12721f9ee8795e12c6f72021b17b536ecb3a217fe2cf3081006fe2d5edc6`），用[只读解析器](https://github.com/1126188417/caihong-macos-8gb/blob/eae214857405643576da3411226db1afa8310c3d/tools/batch/ram_review.py)检查 10 个成员的 CRC 和四份旧 Android 容器。`historical.zip`、`historical-audit.json` 只在私人目录内保留；**旧文件不是批准的候选**。分别核对 v2/v4 头、页对齐、内部报告中的长度和摘要、gzip 展开结果、追加 DTB、v2 独立 DTB 和完整 FAT16 回读。V2 两份各 17,575,936 B，V4 各 17,432,576 B。

- 文件中的 BootShim 112 B，ARM64 头标记、分支和长度字段通过，SHA-256 `edf849b076d3ead454dd98e692cc6fb1e17c478ebe15dc131ce10fc8528d0f36`。FD 为 4,194,304 B，检查 AArch64 入口分支及 FV 签名。旧 interactive / reset FD 与本轮对应 FD 的完整摘要一致（前缀 `f49282be85cd`、`f02cf5d3ada5`）。真实入口 PC、X0、异常级、复制和缓存状态未知。
- 文件内 DTB 为 146,707 B，SHA-256 `0938ffec2c5b871dbc80515a05cdbad36a7644e58ac58a8876b31972eb61076f`，与本次单独取回的 Arch 镜像中按页偏移提取的 DTB 一致。它不是实时原始 FDT。
- **v2 地址红线**（半开区间）：按头声明，16 MiB initrd 为 `[0xa8100000,0xa9100000)`，DTB 为 `[0xa9000000,0xa9023d13)`，全部 146707 B 落入前者，tags `0xa8f00000` 也在其中。若解压后的 Shim + FD 从声明的 `0xa7108000` 连续放置，将到 `0xa7508070`，与 `UEFI_FD_Reserved` 有 32880 B 交集。这是**按假定落点的冲突**，不是文件内部字节覆盖，也不是已经证明的真机故障。Shim 中目标基址为 `0xa7100000`，不要把输入和最终 FD 落点混用。历史 V12 的 initrd 在 `[0xb6fff000,0xb7fff000)`，说明不能只靠头字段推断 ABL 行为。v4 并不自动解决问题，实际 vendor_boot、init_boot、DTBO、槽位匹配和装载顺序未知。
- FAT 菜单只有 reset 和 tools，默认 60 秒 reset。独立探针 90 秒，起点不同；按键、固件后续处理、硬件看门狗都可能混淆。变量服务、BDS 变量增删、未知存储驱动、退出服务和复位路径均需审查。尽管离线组检查了 RAM-only、未收录指定 UFS 驱动，**仍不能宣称实机全程无写入**。
- 现有计数器和输出端不构成独立留痕；无获证的可保留 RAM、无原厂实选 FDT、无经过恢复演练的返回路径。故不预留猜测地址、不向未知分区写回执、不启动任何旧产物。

## 5. XNU 与未来可放弃 Arch 的 256 GB 规划

- [历史 H3](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50590228293)：本轮重查日志，能核对 142,770,176 B 候选记录和 `loadable=false`、`runtime_qualified=false`。此前报告有 FAT 回读和 256 块对照，但查询不到可重新下载的 H3 产物。没有在本轮重建或回读那份 XNU 本体，不能仅按大小拼接不同提交。缺同次可验证的预链接输入、配置与 ADT 配对、目标 EFI 文件回读、完整系统卷、适配的策略材料、签名和完整性等价证明。没有降低验证要求。
- 本轮重跑的是合成 ADT/主机加载器：6 GiB 是地址跨度而非连续可分配内存，排洞后 5974 MiB；113377280 B 低地址候选未证实被 XNU 采纳。压缩池、显示和最终 EFI 所有权未放行。
- 未来只把既有 userdata 区间 LBA 3769068–61305850（含首尾）作为**最大研究预算**：235670663168 B，约 219.49 GiB。若只按现有测试的 1+17+82 GiB 最低总量计算，算术余量 128296480768 B，仍未扣除必要对齐、容器元数据、快照及增长空间。不是可用 GPT 空洞或执行布局。现有内部空隙为 0，固定数据末端越出整盘 255918604288 B，旧直连路径还要求 14 GiB 地址跨度；单纯删除 Arch 不会解决。任何重规划须先导出真实 GPT 主备表，核对 GUID、扇区、分区类型和引导器依赖，不跨 LUN，不动 bootloader 链或假定 `super` 可删除。
- 保留整套现有启动相关分区：至少双槽 XBL / XBL_CONFIG、ABL、UEFI、boot、init_boot、vendor_boot、dtbo、vbmeta 各链及 recovery；同时保留安全固件、TZ、HYP、AOP、devcfg、qupfw、keymaster、modem、DSP、cpucp、misc、metadata、persist、frp、devinfo、厂商保留区和 GPT。该列举不是删分区白名单。没有完整 ColorOS、可验证整盘回退、故障后外置恢复介质与恢复演练前，不进入破坏性阶段。

## 6. 无屏进度：按阶段验收，而不是用秒数猜位置

**最早盲区是主机最后一个协议结果与 CPU 首次可观察执行之间。** 即使将来 Windows 收到 `OKAY`，也只能证明相关协议命令得到应答；不能证明 ABL 已跳转、ARM 已执行、屏幕已亮。没收到某条记录只表示缺证，不能自动归因于前一阶段。

| 编号和位置 | 可产生的信号、证据等级 | 接收端 / 跨重启保存 / 取回 | 能判定什么、不能判定什么 |
| --- | --- | --- | --- |
| 01 Windows 传输 | 历史曾可 fastboot；这轮只模拟查询，未传输 | Windows 本地 UTC 日志；主机文件保留；检查 `private.jsonl`。未来传输工具还需单独保存自身输出 | 可确认枚举或具体协议结果；本工具只采自己的查询，不能旁听传输或归因掉线 |
| 02 BootShim | 历史镜像头、分支和回读属静态；V8 是旧 Arch 临启，不是本固件 | 入口、复制前后适合打点，未验证物理接收端；无已知可跨复位读取的缓冲区 | 有确切入口回执才可排除完全未执行；画面保留不算回执 |
| 03 SEC | 历史 V18 有 `V18_SEC_PASS`，仅隔离入口片段返回 Arch；V21 是模拟 | 当次返回后由 Arch 取标记，不是掉电留存；本轮编译不等于完整进 SEC | 不能推断平台初始化、内存表或 DXE 已完成 |
| 04 DXE | 静态 APRIORI、主机事件与 GOP；可在 Core 派发、PCD、变量、注册结果处打点 | Advanced Logger 在内存，面板标记可能被重绘；无已验独立外送或持久接收 | 顺序不等于成功安装协议；90 秒复位、硬件 watchdog 现象均不可单独归因 |
| 05 BDS | 主机模拟等待、路径解析、LoadImage 请求；建议区分等待前后、选择、文件读取 | 仅主机回执与 CI JSON 能保留；设备无独立接收端 | 排除特定模拟输入必然失败；不保证真实变量或真实文件读取成功 |
| 06 应用 | PE 已核对，未执行。入口、配置和控制台初始化是候选点 | SerialIo 仅有消费者证据，RELEASE 串口库无有效输出；无实测接线 | 模拟请求不等于 `StartImage`，更不是已经进入应用 |
| 07 菜单 | 两处图形标记、菜单事件与静默轮询均属旧主机测试 | 面板短暂信号，若有须外部录像；重启不保留。主机固件记录是模拟 | 图形菜单标记可支持到达绘制点；黑屏不能单独定位；无 XNU 菜单项 |
| 08 XNU | 历史 H3 仅主机回读；入口与返回码是未来点 | 未落实独立输出；没有经本机验证的 panic 接收器 | Linux pstore 不会自动接收 SEC、DXE 或 XNU 故障 |

### 20 字节阶段回执的边界

[示范产生器](https://github.com/1126188417/caihong-macos-8gb/blob/eae214857405643576da3411226db1afa8310c3d/tools/batch/trace_host.c)和[解码器](https://github.com/1126188417/caihong-macos-8gb/blob/eae214857405643576da3411226db1afa8310c3d/tools/batch/receipt.py)仅供主机验证，**没有写入平板固件，也没有假设内存地址或持久后端**。每条为小端 `CH10`、64 位尝试号、16 位序号、8 位阶段、8 位状态、前 16 字节 CRC32。0 是到达、1 是明确报告超时、2 是明确报告错误。演示使用顺序里程碑且序号等于阶段；完整到菜单也可以结束。真实使用须为每次尝试选择独立非零编号并能把它传给接收端，样例固定编号不能用作真机防重放。CRC 只检错，不认证。错误后追加、跳号、重复、截断、旧号、空输入和坏 CRC 都不能提升最后确认位置；`complete` 只说明样例序列完整。主动超时包和完全沉默有本质区别。

主机注错：正常样例最后为 menu、超时样例为 bds、错误样例为 dxe，旧尝试无确认阶段。示例文件在私有包 `supplement/samples/`，用 `python3 -IB supplement/receipt.py supplement/samples/normal.bin 0x1234` 可离线复核。若后续找到厂商说明或实证接收端，最小验收是：同一尝试号至少收到两个不同真实阶段，注错时只确认至最后有效包，复位后能从外部取回，旧号不混入。绝不能把这一模拟格式描述为已有真机日志。

## 7. 交给 Windows 的最少操作与停止条件

**本轮亲测**：官方 PowerShell 7.7.1 Linux ARM64 发布包校验后，仅在临时目录使用。断网沙箱 `-SelfTest` 通过；另以本地假进程代替外部工具，实际测试 stdout/stderr 分离、UTC 日志、单设备、模拟掉线/重连及再次查询。再把工具 ZIP 解压，复跑自测。CI 也只执行 `-SelfTest`。**未测**：Windows PowerShell 5.1 实机、Windows 驱动、实际 USB 断线、真实 fastboot 的输出及返回 bootloader。未把平台模拟当成已连通。

- [只读脚本](https://github.com/1126188417/caihong-macos-8gb/blob/eae214857405643576da3411226db1afa8310c3d/tools/batch/windows/Caihong-ReadOnly.ps1)，SHA-256 `16d3a9552e5de28c34edb4f66cd466513a843917124c5d20d7d100df9feb285f`。单独交付 `caihong-r10-windows.zip`（只含脚本及说明，SHA-256 `c23bfa36fb3eff4d8f72ab81d470f655b8025425d4b0aa41fc2a116c8f4e0dfd`），不含设备镜像、驱动或私人档案。
- **先转存，不接设备**：旧的 18 分区 ZIP、当前 `~/caihong-r10-private.zip` 与配套 `.sha256`、个人数据分别复制到机主控制的加密存储。未指定已挂载的私人外置目的地；无本次上传，旧云端备份不含本轮新增内容。新 ZIP 含真实启动参数、设备树、分区标识和日志，权限 0600 不是加密，严禁分享。分别比较源端与 Windows 的 SHA-256，再用私有包 `Verify-Copy.ps1 -Folder <解压目录>` 核实清单。已在本机用 Python 校验 84 份文件及 ZIP 内每个成员，又用 PowerShell 独立验过清单；Windows 上必须再次验证。
- **先自测**：解压公开工具包，在其目录运行 `./Caihong-ReadOnly.ps1 -SelfTest`，不需要平板或 fastboot。准备可信 [Android Platform-Tools](https://developer.android.com/tools/releases/platform-tools)、兼容驱动和直连数据线。若执行策略阻止脚本，停止核实，不要绕过。
- **后续仅在另行确认、平板已经处于 bootloader 时**：按包内说明给出可信 `fastboot.exe`、`arch-release.img` 和本报告的参考摘要。脚本只做 `devices` 与指定同一设备的 `getvar product/current-slot/is-userspace/unlocked/max-download-size`。文件只做本地校验，绝不传输。要求唯一设备、`pineapple`、B、`no`、`yes`，下载上限能解析且不小于文件大小。只读查询以退出码和字段共同判定；需要重连验证时检查重新出现的是同一标识并完整复查。日志在 `%LOCALAPPDATA%\CaihongPrivate\<本次目录>\private.jsonl`，只保存在 Windows 本地。预检不能确认 B 槽内容、A 槽可用性、真正下载能否成功或 Windows 能接收固件日志。
- **物理返回依据**：[LineageOS 的 OPD2404 对应机型页](https://wiki.lineageos.org/devices/caihong/variant1/)列的是**设备已关机**时音量上、音量下与电源组合进入 bootloader。此处记录证据，不要求本轮尝试。不能把冷关机组合外推为任意黑屏或计数器挂死后的强制复位方法。历史 A 槽曾不可启动，B 槽是唯一已知可启动系统；不能拿 A 当救援槽。旧 fastboot 可用不等于改动后还能再进。后续如获单独授权，最低证明是：不依赖 Arch 运行、可重复进入 bootloader，并在 Windows 前后确认同一设备、正确模式与槽位；挂死后的强制返回与启动链损坏恢复仍须分别验证。
- **必须停止**：缺少经过复验的离机副本、设备为零/多台或身份变化、字段缺失/冲突、fastbootd、槽位异常、锁定状态不明、摘要/大小不符、持续掉线、无法证明重返 bootloader、没有独立接收早期信号、地址冲突未解，均不进入试启。即使预检全过，也只交回脱敏状态，不启动、不刷写、不更改分区。若需继续，按本报告受测 SHA 和运行号复核既有证据，先补接收端与恢复条件，不重复生成同类固件。

**交付点：停在 Windows 操作前，等待机主与 ChatGPT 独立复核。**
