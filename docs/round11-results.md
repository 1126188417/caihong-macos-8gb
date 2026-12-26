# Caihong 第十一轮｜离线复核与证据交付

**建议：停在 Windows 操作之前，独立复核后最多进入只读预检。** 不具备临时启动或刷写放行依据。旧包文件内部没有把 DTB 和 initrd 放到同一偏移；按声明地址，两者完全相交。不同写入顺序的结果不同，不能据此断言发生过真机覆盖。另一处更早的风险是：若解压入口按 v2 头落在 `0xa7108000`，复制会写到 BootShim 自己仍要取指的区域。没有新固件的实际 PC、X0 或缓存状态。

- 仓库 [1126188417/caihong-macos-8gb](https://github.com/1126188417/caihong-macos-8gb)，开始时 `main` 和 `ci/caihong-batch` 同为 [`2002f361105b8eb07fe7da376f89bfa8c203d23c`](https://github.com/1126188417/caihong-macos-8gb/commit/2002f361105b8eb07fe7da376f89bfa8c203d23c)，无运行中批次。受测代码 [`881d776bf0b4a3c2980f9cd26aa92e6335b0d658`](https://github.com/1126188417/caihong-macos-8gb/commit/881d776bf0b4a3c2980f9cd26aa92e6335b0d658)，测试分支 `ci/caihong-batch`。[运行 51927007259](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51927007259)。
- **采集范围**：本轮只做了普通用户被动读取。未运行 sudo、未读原始块设备，因而原始 FDT、主备 GPT 和 18 个当前分区摘要等均未核实。不是“高权限采集成功”。不以旧 ZIP、标签一致或重建树代替上述证据。
- 设备一加平板 Pro / `oneplus,caihong` / `qcom,sm8650`。本机服务记录 B，根 `/dev/sda14` ext4，不等于 fastboot 实时槽位报告。历史 A 槽不可作为救援。本轮未执行真实 adb 或 fastboot、未重启、未切槽、未挂载新设备、未修改引导或分区，未生成设备启动包。

## 交付状态与复核入口

**63 PASS / 0 FAIL / 0 SKIP**（包含准备步骤），自动触发一次，batch 作业 5 分 57 秒。核实日志和 JSON：保留[第十轮 61 项](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51914709939)及旧反例，新增 `v2 lifetimes` 和 `initrd consumers`，增强 `stage records` 与 `Windows parser`。十组 FD 的审计字段与 R10 完全一致，计 4 种应用 PE。通过表示按预期检测危险假设，不表示已修复固件。CI 计数不包括本机权限缺项。

- [唯一产物](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51927007259/artifacts/17903743300) ZIP 10267 B，SHA-256 `87a4d0ad19a2a07fc092c0968b07a6c0f30a8a93bca86f32c592451f8b97dbc2`；仅含 `batch-report.json` 98119 B，SHA-256 `061a2a748bcb53e2d9f810b21559e7e5984c12634f96deafd3f48756be6dfee6`。已回读目录、CRC、锁定输入及受测 SHA。`hardware_tested`、`android_image_built`、`xnu_built` 均为 false。实际采集独立于 CI，私人数据未进入仓库。
- 增量目录 `~/caihong-r11-private/` 为 0700；`~/caihong-r11-private.zip`（123752 B）及 `~/caihong-r11-private.zip.sha256` 均为 0600。清单 23 份文件共 607654 B，不含清单本身。Python 逐文件校验、压缩回读、SHA-256 和本地 PowerShell 清单复核通过。未加密，严禁公开。**本机副本不等于离机备份；离机副本未验证。** R10、旧备份包与本次增量互不替代。
- 私有目录 `REVIEW-ONLY.json` SHA-256 `fc2afcce2325cdf938f151ab1edd0cbe5d5972694fd06a74779d89045238d335`，仅为审查状态，不能启动。`v2-audit.json` 是旧包的再分析结果。公开代码：[地址模型](https://github.com/1126188417/caihong-macos-8gb/blob/881d776bf0b4a3c2980f9cd26aa92e6335b0d658/tools/batch/lifetimes.py)、[边界断言](https://github.com/1126188417/caihong-macos-8gb/blob/881d776bf0b4a3c2980f9cd26aa92e6335b0d658/tools/batch/lifetime_tests.py)、[驱动夹具](https://github.com/1126188417/caihong-macos-8gb/blob/881d776bf0b4a3c2980f9cd26aa92e6335b0d658/tools/batch/initrd_host.c)。本机跑过独立的公开历史件读回、顺序与数据搬运反例、PowerShell 假进程和回执进程重读。历史真机结果只引用[档案](https://github.com/1126188417/caihong-macos-8gb/blob/2002f361105b8eb07fe7da376f89bfa8c203d23c/docs/history.md)，没有重复实机操作。

## 本轮新增实测与证据缺口

- 本地普通用户脚本、日志与摘要分离。只访问已有接口，逐项限时；采集开始时用户文件系统可用 188486397952 B。当前及上一次内核日志分别有 2066、1028 行带单调时间的记录，关键字过滤未见 `ramoops`、`pstore` 或指定复位原因；不等于从未崩溃。未公开原始日志、启动参数、个人文件或标识。
- `/sys/firmware/fdt` 权限不足。`dtc -I fs` 重建 148411 B 的运行树，与 R10 重建件一致，不是原始 FDT。13 个非空 RAM 段、32 个固定保留段与上轮逐项一致。当前 `/chosen` 未提供 `linux,initrd-start/end` 或 `stdout-path`。Linux 的可见树不能代替另一轮加载器传入的 X0。`/proc/iomem` 地址被遮蔽，不是空内存；debugfs memblock、时钟、复位摘要与串口详细状态权限不足。
- pstore 目录不能列出，**记录数未知**；systemd 归档可读，0 项，服务 inactive、ConditionResult=no。ramoops 驱动路径存在，未见设备绑定或运行树对应节点；参数权限不足，pstore backend 参数为 `(null)`，不足以证明所有后端均未启用。R10 内核配置为 PSTORE=y、PSTORE_RAM=m。服务配置的注释默认值提示 external / Unlink=yes，不能假设重启后源文件一直存在。未改设置或清理任何记录。
- 当前 6 个 UFS 逻辑单元、139 条内核分区信息与 R10 的 sysfs/udev 元数据相同。按标签全局唯一性、父盘、容量和边界复核了旧包 18 项。只比对了系统导出的映射，**没有读实际分区内容**；主备 GPT 头、CRC、表项字节和 18 份现状摘要均 UNKNOWN。未触碰 userdata 的原始块内容。
- R10 私有 ZIP 的整包 SHA-256 与本地校验单一致；验证 ZIP 目录、CRC、清单及 84 个文件与原目录的大小和摘要。旧 18 分区 ZIP 的预期整包摘要和 19 个成员摘要也复查通过。原件保留。不是恢复演练，不能从“档案完好”推出“设备可恢复”。

## v2：把文件、装载和存活期分开

[固定历史批次](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51623081461) 的公开 ZIP SHA-256 `2cdb12721f9ee8795e12c6f72021b17b536ecb3a217fe2cf3081006fe2d5edc6`。本轮对 R10 留存件重新验哈希、CRC、v2/v4 头、gzip 展开、FD、DTB 和 FAT，未提取成新的设备启动包。下面均为字节半开区间；**文件偏移不等于物理地址**。

| 旧 v2 内容 | interactive 文件偏移 | reset-probe 文件偏移 |
| --- | --- | --- |
| 头及页内填充 | `[0,4096)` | 同左 |
| gzip(Shim + FD) | `[4096,501001)` | `[4096,501485)` |
| 紧随 gzip 的 DTB | `[501001,647708)` | `[501485,648192)` |
| 16 MiB raw FAT initrd | `[651264,17428480)` | 同左 |
| v2 头另列的独立 DTB | `[17428480,17575187)` | 同左 |
| 文件末端（含页填充） | `17575936` | 同左 |

两份包的 kernel 字段长度为 643612 / 644096 B，均包括追加树。两处 146707 B 树逐字节相同，SHA-256 `0938ffec2c5b871dbc80515a05cdbad36a7644e58ac58a8876b31972eb61076f`。独立树与 FAT 在文件中正好相邻，**不存在文件字节重叠**。不能从两个副本判断引导器实际选用哪一份或是否另行生成树。

| 对象 | 头声明或假设 | 有效期与风险 |
| --- | --- | --- |
| initrd | `[0xa8100000,0xa9100000)` | 加载写入后至最后一次块读取。若保持原位，晚到的覆盖可能改变读到的扇区。 |
| DTB | `[0xa9000000,0xa9023d13)` | 应在 SEC 保留 X0、DXE 取 HOB、读取 `/chosen` 期间保持有效；与上述 initrd 交集 146707 B。树被修订扩展后大小可能不同。 |
| tags | `0xa8f00000`，位于 initrd 内 | 只有一个指针值，无实际写入大小、使用方式和时刻。不能当作另一段已确认的 DTB 覆盖。 |
| 入口与解压窗口 | `0xa7108000` 起，假设连续展开 4194416 B 至 `0xa7508070` | 在复制完成及跳转前，输入源和残余指令仍在使用。与 `UEFI_FD_Reserved [0xa7500000,0xa7600000)` 交集为 32880 B；“保留”不等于已证明会被别的组件同时写入。 |
| 最终 FD | `[0xa7100000,0xa7500000)` | 由 Shim 目标常量和 FD 大小确定，不是实测入口；复制后才交给 SEC。 |
| 历史 Linux 观测 | `[0xb6fff000,0xb7fff000)` | 交接资料引用 V12、V15、V16、V18；仓库历史及模拟也沿用该地址。未逐次复验历史原始日志。本轮只作反例：若仅把 initrd 移至此处，与头声明树交集变为 0；不推断新固件落点。 |

### 风险 A：危险的可能是活指令，而不只是数据重叠

[BootShim.S](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/BootShim/BootShim.S) 与[镜像大小补丁](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/patches/bootshim-image-size.patch)：112 B Shim，`_Payload` 起始为入口 +112；源等于目标时直接跳转，否则每次先读再写 16 B，向前复制 4 MiB。已对照固定 Shim SHA-256 `edf849b076d3ead454dd98e692cc6fb1e17c478ebe15dc131ce10fc8528d0f36` 和关键指令字。

- **前提**：解压入口真的在 `0xa7108000`。源为 `[0xa7108070,0xa7508070)`，与目标交集 4161424 B。源高于目标，向前复制不会覆盖未读源。本地按两份真实 FD 分别模拟 262144 次数据搬运，最终字节一致。**没有执行 Shim**。
- 同一前提下，尚待取指的循环与跳转字节在入口 `+0x54` 至 `+0x6c`（不含）。按从 1 起的存储序号，第 2054、2055 次写覆盖 `[0xa7108050,0xa7108070)`，包含这些指令。两份 FD 写入值均与原指令块不同。数据搬运成功并不能证明正在执行的代码能安全完成搬运。是否实际取到变化后的字节，取决于入口、重定位、映射、I/D cache 与执行时序；没有这些证据，**不是已证故障或确定停止点**。
- **反证**：若实测入口让活指令完全处于目标之外，或源等于目标而跳过复制，则上述自覆盖路径不成立。若源低于目标且重叠，则另有向前复制损坏未读源的风险。已测等址跳过、方向相反、相邻无交集、单字节相交、包含、越界和页边界变化。未根据假设更改任何基址。

### 风险 B：同一交集，两种写序，结果不同

- [板级 SEC 补丁](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/patches/mu-entry-fdt.patch)保存的是传入参数并放入 HOB，不能保证指向的树一直完好。[PadInitrdDxe](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadInitrdDxe/PadInitrdDxe.c#L72-L149)检查范围并搜索 `UNXNFAT1`。历史 `payload-menu.img` SHA-256 `860a75aa5ac15fd9617a906d7cf99ed4a452555f5e4042e749b1880ea21bd756` 是原始 FAT16，没有该签名。板级入口返回 `EFI_NOT_FOUND` 不等于所有后续加载路径都失败。
- [共享驱动](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.c#L211-L347)另读 HOB 和 `/chosen`，可发布未压缩数据。源码中的 [DXE Dispatcher](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Core/Dxe/Dispatcher/Dispatcher.c#L519-L532) 也不能仅凭前一驱动的返回码判定整轮停止。实际调度未观察。
- **树后写**：旧 FAT 偏移 `[0xf00000,0xf23d13)` 为零，FAT 两份表相同，簇 30435–30721 全标为空闲。将原树放进内存副本后仍能解析菜单 `reset/tools`。另在注入合法主机指针的树上，模拟 BlockIo 可读回树所在扇区。空闲簇只是该固定样本的结果，不表示可以复用作日志区。
- **initrd 后写**：若同一地址仍是 X0 所指树，后写的零区会损坏树头。注错时板级入口拒绝，共享入口可返回 `EFI_SUCCESS` 却未发布 BlockIo。**“入口返回成功”不能替代“安装成功”**。另测缺失属性、零长度和合成 512 B 前缀：给 raw FAT 加前缀后它未被板级扫描剥离，卷首签名移到下一扇区，不能由 BlockIo 成功推断文件系统可挂载。
- [宿主测试](https://github.com/1126188417/caihong-macos-8gb/blob/881d776bf0b4a3c2980f9cd26aa92e6335b0d658/tools/batch/initrd_replay.py)用固定版本 C 函数、libfdt 和模拟 HOB/服务，在临时进程内执行；没有把物理地址映射给主机。CI 用带扇区签名的零填充夹具，本机还用真实历史 FAT 复跑并开启 UBSan。没有验证真实 ABL、压缩负载解码、完整 FAT 驱动或固件跳转。若以后拿到的真实 FDT 与 initrd 已重定位并互不相交，上述覆盖解释即被排除。

## 失败后的证据能到哪里

最早盲区仍是**主机最后一个协议应答之后，至第一次可由独立接收器确认的 CPU 执行之间**。本次没有这样的物理接收器。下面的“没有证据”不等于“没有执行”。

| 阶段 | 信号及证据等级 | 接收、跨重启和取回 | 当前最后可判定位置 / 盲区 |
| --- | --- | --- | --- |
| Windows / ABL | 主机 UTC、查询退出码、stdout/stderr；本轮仅假进程 | Windows 的 `private.jsonl` 可保留。只记录脚本自己的查询 | 只能定位至响应的命令和连接变化。`OKAY` 不证明跳转；掉线不能区分拔线、复位和故障。 |
| BootShim | 入口、复制前后为候选点；历史字节和主机模型 | 无已验外部接收或持久介质 | 仅知道打包、输入和复制假设，未见目标 PC。 |
| SEC | X0/HOB；历史 V18 仅隔离片段有 `V18_SEC_PASS` | 历史回到 Arch 后观测；非掉电持久记录 | 可支持当时片段，不证明本包完成 SEC 或进入 DXE。 |
| DXE | 驱动返回、BlockIo 发布、Advanced Logger、GOP 标记；仅源码和模拟 | 内存日志未证实跨复位；画面须外部录像。无已证实的 USB Device 提供者或独立串口接收器 | 新增主机证据能区分入口返回与实际模拟安装；真实调度和复位来源未知。 |
| BDS | Stall、输入与定时器陷阱、模拟 LoadImage 请求 | 只在主机测试和 CI JSON 中留存 | 第十轮边界仍有效：计数器停滞时不能依赖共享 Stall 或定时器。未证明 StartImage。 |
| 应用与菜单 | 程序入口、首次绘图和菜单等待；仅模拟/静态 | 图形会被覆盖，未见真实留痕；不是 pstore 后端 | `menu-poll` 不保护应用前路径；60/90 秒起点不同，不能用黑屏时长定位。 |
| XNU | 旧 H3 为候选文件回读；没有设备入口回执 | 无已验证的 panic 导出端 | 旧菜单没有 XNU 项；Linux 日志不能代收早期固件或 XNU 故障。 |

### 主机回执和故障注入

[解码工具](https://github.com/1126188417/caihong-macos-8gb/blob/881d776bf0b4a3c2980f9cd26aa92e6335b0d658/tools/batch/receipt.py)保留原命令，新增目标阶段参数。旧版七条记录到菜单可为 `complete`，不等于到达 XNU。指定 `xnu` 后同一输入为 `prefix-only`、最后 `menu`、非零退出。即便 `target-recorded`，仍标记 `device_proof=false`。只接受从头连续的记录，CRC 只检错不认证；丢失最早一段后不跨缺口猜测位置。

- C 产生器、独立进程读档：正常到菜单、主动超时止于 BDS、主动错误止于 DXE、旧尝试无有效位置；另测乱序、重放、坏尾、沉默。七条各 20 B 的样本对全部截断边界和逐字节翻转做回归。**只证明主机文件跨进程可读，不证明复位能保留回执**。没有在设备布置写入端，没有占用保留 RAM 或未知分区。
- 主机复核示例：在 R10 私有目录内用 R11 的 `receipt.py` 读取 `supplement/samples/normal.bin`，尝试号 `0x1234`，分别指定 `menu` 和 `xnu`。这是固定夹具，不是实际尝试号。只有未来同一真实尝试有外部接收、两个可区分阶段和可跨复位取回的记录，才能把对应边界标为实证。

## Windows 前的最少动作和停线

1. **先转存，不接平板**。将旧 18 分区 ZIP、R10 和 R11 两套私人包及其 `.sha256`、个人资料分别转存至机主控制的加密介质。源端清单不是离机验证。分别解压后用各自的 `Verify-Copy.ps1 -Folder <目录>` 检查逐文件摘要。私人包、原始日志、命令行、设备标识不要发给 ChatGPT、GitHub 或第三方。只交本报告。
2. [Windows 只读脚本](https://github.com/1126188417/caihong-macos-8gb/blob/881d776bf0b4a3c2980f9cd26aa92e6335b0d658/tools/batch/windows/Caihong-ReadOnly.ps1) SHA-256 `63d2fdc948c772f314eb1e7d58094f504e9ed0003331c41407a26b5fcb1770f0`；单独交付 `caihong-r11-windows.zip`，SHA-256 `b21d20ede3e81dbc65c8238b31f509d8ecb66d808bed799510bbca18b92c9e23`。先在 Windows 解压目录执行 `./Caihong-ReadOnly.ps1 -SelfTest`。本轮修正空值跨行误读及空字段和有效字段并存的误判；已在 Arch 隔离的 PowerShell 7.7.1 自测，另用假进程模拟 stderr、断连、同号重现及重新查询，打包后再次自测。没有真实 Windows 或设备结果。
3. **后续另行确认才做实机查询**。仅当机主已确认处于 bootloader fastboot，用可信 Platform-Tools、参考文件及其独立摘要运行包内只读检查。唯一设备、`pineapple`、槽 `b`、`is-userspace=no`、`unlocked=yes`、下载上限覆盖参考文件，且无字段缺失、冲突或异常掉线才可记录通过。参考文件只计算摘要和大小，不传输。不能凭此授权临时启动。
4. [LineageOS 对应机型资料](https://wiki.lineageos.org/devices/caihong/variant1/)是**关机状态**音量上、音量下和电源组合的历史依据，不是任意黑屏下强制返回的实测。旧 Arch 参考文件还依赖以读写方式挂载 userdata，不能作为独立救援系统。需另行证明不依赖当前 Arch 可重复回到 bootloader，并在 Windows 同号重新枚举，且另有启动链故障恢复保障。**不能通过主动制造挂死来代替验证**。
5. 缺经验证的离机备份、独立恢复能力、启动落点或早期接收器，均不进入镜像试启。身份或模式不符、超时、掉线未恢复、摘要不符也立即停止。本轮离线候选只有布局检查、驱动回放和回执解析，不是可启动文件。完整 UEFI、XNU 和桌面仍无本机证明。

**本报告交付即止，等待机主和 ChatGPT 独立复核。**
