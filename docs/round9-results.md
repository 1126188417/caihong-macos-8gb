# Caihong 8 GB + 256 GB｜第八、九轮合并复核报告

2026-12-26 · 一加平板 Pro OPD2404 · SM8650 · 仅离线开发

**结论：第八轮查“模块和依赖在不在”，第九轮查“前一环节写出的数据能否被下一环节使用”。** 在模拟固件服务可用、能按路径取回应用文件的前提下，锁定版本的注册逻辑和 Mu 启动项解析、筛选逻辑能串通到模拟 `LoadImage` 请求。发现两条能让菜单没有机会出现的条件，但没有真机证据表明哪一条实际发生，也没有证明已经进入菜单。不能据此认定黑屏已修复。

## 1. 两轮记录与范围

| 轮次 | 受测 SHA 与运行记录 | 通过 / 失败 / 跳过（包括准备步骤） |
| --- | --- | --- |
| 第八轮首测 | [a5fd62e](https://github.com/1126188417/caihong-macos-8gb/commit/a5fd62ea0355ecfd13d28017765174a80a166fcf) · [51897820290](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51897820290) | 52 / 1 / 0，漏计链接库带入的 PCD 依赖 |
| 第八轮复测 | [945bc34](https://github.com/1126188417/caihong-macos-8gb/commit/945bc34ac430a61ebe91c7a44dbc548520bb236f) · [51898732623](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51898732623) | 53 / 0 / 0，依赖检查已修正 |
| 第九轮 | [受测代码](https://github.com/1126188417/caihong-macos-8gb/commit/537b9fab654bbcd4b83106570e5f12ca849a5a4c) · [Actions 51911461458](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51911461458) | **55 / 0 / 0**，首跑通过 |

第九轮以 [第八轮文档基线](https://github.com/1126188417/caihong-macos-8gb/commit/deeabd35f36d5287fc73f9c03f8dcaa019185510) 为起点。完整受测 SHA：`537b9fab654bbcd4b83106570e5f12ca849a5a4c`。本报告和其余索引文档在受测代码之后单独提交。两轮是累积回归，不能把两次通过数相加当成不同功能。第八轮[完整证据与源码定位](https://github.com/1126188417/caihong-macos-8gb/blob/deeabd35f36d5287fc73f9c03f8dcaa019185510/docs/round8-results.md)保留。

## 2. 第九轮：测试实际跨过了哪些边界

[宿主编译与校验](https://github.com/1126188417/caihong-macos-8gb/blob/537b9fab654bbcd4b83106570e5f12ca849a5a4c/tools/batch/round9.py)固定 5 份源码的换行规范化 SHA-256，在独立临时目录提取以下函数。它们编译为主机程序，不在主机或平板执行 ARM64 应用。

1. [UniXNUDxe.c:39–236](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Driver/UniXNUDxe/UniXNUDxe.c#L39-L236)：实际 `FvHasFile`、`FindApplication`、`BuildLoadOption` 和 `UniXNUDxeEntry`。模拟两个 FV2 句柄、设备路径、读取结果和全局变量服务。`SetVariable` 复制数据，读端重新分配并回读 BootOrder 与 Boot####，不用写端原指针。设备路径是合成 FV 节点、实际应用文件 GUID、结束节点，不是设备采集路径。
2. [BmLoadOption.c:714–1214](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiBootManagerLib/BmLoadOption.c#L714-L1214)：实际名字、长度、路径校验、变量解码和顺序读取。检查 `UniXNU` 描述及 `unixnu:firmware` 可选数据。损坏路径长度会进入模拟存储的失效项清理分支；不会改 EFI 变量。
3. [BdsEntry.c:377–439](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/BdsDxe/BdsEntry.c#L377-L439)：实际 `BootBootOptions` 筛选。第八轮已测试的等待逻辑不在这条路由内；假设已走到常规 BootOrder，不重演完整 BDS 调度、控制台、热键、BootNext 或恢复路径。
4. [BmLoadOption.c:1297–1444](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiBootManagerLib/BmLoadOption.c#L1297-L1444) 校验 PE 头和应用子系统；[BmBoot.c:2052–2096](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiBootManagerLib/BmBoot.c#L2052-L2096) 仅提取非 BBS 分支至请求及缓冲区清理。路径扩展、文件读取和 `gBS->LoadImage` 是[主机替身](https://github.com/1126188417/caihong-macos-8gb/blob/537b9fab654bbcd4b83106570e5f12ca849a5a4c/tools/batch/route_host.c)。最后一个只核对参数并返回 `EFI_ABORTED`，未调用真实加载器或 `StartImage`，没有验证签名、重定位、内核入口或真实固件初始化。
5. **两层输入分开计数。** `boot route host` 使用无代码的 384 B 结构夹具验证接口。`FV to LoadImage` 才使用当轮十份解压 FV 中提取的真实 UniXNU 应用 PE。每组直接路径经私有管道回传第一次模拟请求缓冲区，父进程逐字节比较并复核 `request_sha256 == menu_pe == boot.application.pe`；其余路径在进程内核对负例与请求次数。无 PE 随报告上传。它证明传递一致，不证明真实 FV2 能发现或读取文件。

## 3. 逐场景判据

[完整断言](https://github.com/1126188417/caihong-macos-8gb/blob/537b9fab654bbcd4b83106570e5f12ca849a5a4c/tools/batch/route_cases.inc)。下列数字为每组输入在对应检查点的**累计**请求数；`orphan-retry` 故意沿用 `order-write` 的同一内存存储，类别测试也复用前一个未加载场景。计数不是运行秒数或真机重启次数。

| 场景 | 实际观察 | 模拟 LoadImage |
| --- | --- | ---: |
| direct | 自身卷命中、不枚举，登记 Boot0000 并回读 | 1 |
| fallback | 自身卷无目标，枚举到第二卷，回读路径指向第二卷 | 1 |
| missing-file | 两卷均无目标，未写变量 | 0 |
| first-hit-no-path | 第一卷有文件但没有设备路径，即使第二卷可用也未枚举 | 0 |
| option-write | 第一次写失败，未写 BootOrder | 0 |
| order-write | Boot0000 已存在，写 BootOrder 失败，常规顺序为空 | 0 |
| orphan-retry | 保留上述存储并恢复写入后，新建内容相同的 Boot0001；顺序只含 0001 | 1 |
| reuse | 顺序已含两份 0000，重复登记不再写 Boot####，顺序去重 | 1 |
| inactive | 清除 ACTIVE 后仍能解析，未自动选择 | 0 |
| app-category | 设置 APP 类别，未自动选择；与文件本身为 EFI 应用不是一回事 | 0 |
| zero-path-length | 回读路径长度为零，失效项及其顺序引用被清理 | 0 |
| wrong-fv-file | 改变文件 GUID 后已被选择，但模拟文件后端未命中 | 0 |
| reject-driver | 仅在内存副本将子系统改为驱动，Mu 的 BOOT 类型检查拒绝 | 0 |

**解释：** 首次命中无路径和第二次写入失败都能在读取菜单前产生“没有目标请求”的结果。重试可能出现未被顺序引用的旧项，不是“写成功即自动引导”。上述重试在同一内存存储中，不是断电重启，不能推断变量持久性。未修改上游驱动，也未做真实设备写入。

## 4. 第九轮产物和独立复核

一次合并运行，batch 作业耗时 **6 分 48 秒**。已对照两轮的下载报告和第九轮日志：原 53 项无缺失，新增两项；十份固件的全部旧审计字段（含 FD SHA-256）与第八轮逐一相同。十组各完成 13 个联测场景，共 **130 次场景检查**，不是 130 次启动，也不是 130 份不同的应用。十组只涉及下列四种不同的应用 PE。

| 组别 | 应用字节数 | FV 应用与模拟请求共有的 SHA-256 |
| --- | ---: | --- |
| interactive、reset、watch、display、keep、alpha、early-gop | 87040 | `36962553bc75b5c3c75058306f22f7d964c9e384f20b5ada524e119f9058df90` |
| menu-marker | 87552 | `60bea31a1367d39f9e64fdd9c8f27b6191fce8b3f72fc0b91b2a7026f14d5040` |
| menu-guard | 87552 | `db784ed12e3b4e13c263f2081ad88effd884202ec916253715e287905fa52f44` |
| menu-poll | 88064 | `2d1c4a19731104ee0dcf08267302f2083a266410c93d885c066a0d2097ab2ddb` |

[唯一上传产物](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51911461458/artifacts/17898255655)，保留 14 天。已验证压缩包目录、CRC 和 GitHub 摘要：ZIP 8665 B，SHA-256 `675be84dd98e72e1af0302a8f2480b9ebe96cb84282ba62060865044e00f575e`。仅含脱敏 `batch-report.json`，74764 B，SHA-256 `651a180440174941b678369aa72ac96941643e8fa324bf06f272501e5e93e8ca`。复核时查看 `results.<组名>.details.audit.route` 的 `cases`、`bytes`、`request_sha256`、`image_started`。`hardware_tested`、`android_image_built`、`xnu_built` 均为 false。

独立于 CI 计数，本地断网沙箱复跑了结构夹具和旧注册/BDS 测试，并用 GCC 未定义行为检查复核联测。切换夹具末字节后输出摘要跟着变化；进程缺失、输入过短或 PE 签名字段错误均未得到成功回执。另在一次性副本分别去掉应用查找、去掉 ACTIVE 筛选、改变固件标记，三次均触发预期断言。未把变异副本提交到仓库。

## 5. 第八轮仍然有效的约束

- 十组均包含注册驱动、UniXNU 应用、变量服务和 BDS。注册驱动不在优先调度表中，链接后的依赖是 Variable + VariableWrite + PCD。变量驱动和 BDS 在优先列表，不代表协议安装成功。不能从模块存在推断真机已写 BootOrder。
- 默认延迟连接输入的路径会在常规启动项选择前请求三次 `Stall(1000000)`，仍依赖系统计数器。非空热键路径未检查 `SetTimer` 的模拟陷阱是另一种条件。第七轮 `menu-poll` 只能在菜单内且底层调用会返回时提供预算，保护不了此前路径。
- 机主已提供的 base4 与覆盖层 2、6、10、14 摘要没有解析失败。四个覆盖层新增同一段 splash `[0xd5100000,0xd7c00000)`，未报告行距、格式或实际选择。不得把 Arch 的 12032 B 直接代替固件 12000 B，现有双帧布局将重叠 63488 B。未重读私人备份。
- 黑屏阶段、串口或 USB 独立外送、复位来源仍为 UNKNOWN。历史菜单只有 reset 和 tools，不能用于证明 XNU 启动。原直连 UFS 布局仍不兼容；拒绝项通过不是放行。

## 6. 给下一轮的单项建议

优先把当前的**设备路径与文件读取替身**换成固定版本 `BmIsFvFilePath`、`BmAdjustFvFilePath` 与 FV 文件读取分支，保留底层协议模拟和 `LoadImage` 截止点。用首卷命中无路径、顺序回读后路径失效、第二卷可用三种对照，区分注册时找不到路径和加载前能否重新定位。继续离线，不动平板、B 槽或分区；没有独立观测和恢复证据前不做临时启动。
