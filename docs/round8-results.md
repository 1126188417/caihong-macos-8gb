# Caihong 8 GB + 256 GB · 第八轮离线复核

**定位结论：** 菜单轮询不能保护菜单出现之前的 BDS（固件启动设备选择阶段）。常规路径在读 BootOrder 之前可能先等系统计数器；热键分支还存在一次未检查启动结果的定时器等待。后者在模拟中可复现，但不是这块板默认配置下的首选解释。尚无独立信号能证明真机停在哪一行。保持 Arch 和现有槽位不变。

## 第七轮独立复核

两个远端分支开始均为 [2a43303](https://github.com/1126188417/caihong-macos-8gb/commit/2a4330365dca7c80bb63d35bb042735447db2de6)，没有运行中的批次。复核[上一轮报告](https://github.com/1126188417/caihong-macos-8gb/blob/2a4330365dca7c80bb63d35bb042735447db2de6/docs/round7-results.md)、[日志和下载产物](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51895684976)：受测 SHA `ae8277f7d445ac7422a945f6fa69db2f705f4899`，47 PASS / 0 FAIL / 0 SKIP，10 份 FD；ZIP 6763 B，SHA-256 `f58147921ce2ef650dd7198ce7deaa123f245394a9f3b4e6a30f7d3cbffcc1d8`，与服务端一致。锁定源码的 54 个静默定时器场景在本地再次通过。`2a43303` 随后补入的 8 例注册与合成 ZIP 测试也在本地复跑通过，**没有倒算进第七轮**。

### 已收到的厂商候选摘要

仅分析机主提供的脱敏输出，未读取或上传原备份。[解析工具](https://github.com/1126188417/caihong-macos-8gb/blob/2a4330365dca7c80bb63d35bb042735447db2de6/tools/vendor_display.py) 的仓库文件 SHA-256 与机主校验值一致。`failed=[]` 表示未报告覆盖层应用失败，不表示所有属性齐全。父级地址/长度单元都是 `[2,2]`。

| 输入 | display_memory | splash | 宽、高、stride、format |
| --- | --- | --- | --- |
| base4 | enabled，检测到引用；`ranges=[]` | 摘要中无该条目 | 未报告 |
| 各自叠加 2、6、10、14 | 同 base4 | 四份摘要一致，enabled，未检测到引用；`[0xd5100000, 0xd7c00000)` | 均未报告 |

`ranges=[]` 指没有可报告的非零范围，不能区分缺少 `reg`、零长或不支持的编码；缺字段不等于实测值相同。`referenced=false` 只针对脚本扫描的引用，不代表无人使用。新增的 45088768 B（`0x2b00000`）与板级 `Display_Reserved` 一致，不证明有效帧从区首扫描。`actual_selection_known=false`，不能证明实际 DTBO、引导器修订、行距或像素格式。按既有布局，12032 替换 12000 后增加 67840 B，扣除帧间空隙 4352 B，仍侵入尾帧 63488 B。本轮未改写显示参数。

## 第八轮验证记录

- 首次合并运行 [51897820290](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51897820290)，提交 [`a5fd62ea0355ecfd13d28017765174a80a166fcf`](https://github.com/1126188417/caihong-macos-8gb/commit/a5fd62ea0355ecfd13d28017765174a80a166fcf)。52 PASS / 1 FAIL / 0 SKIP。10 组都编过，唯一失败是 `boot FV dependencies`。原检查错把 INF 的两个变量协议当成完整依赖，实际十份注册驱动都多了 `13a3f0f6-264a-3ef0-f2e0-dec512342f34`。首轮 ZIP 的 SHA-256 为 `07fc22bc2af1571b01f95072cd653549c0c1b612c19e60ad8ca195ad21060a40`。
- [DxePcdLib.inf:61–62](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdePkg/Library/DxePcdLib/DxePcdLib.inf#L61-L62)声明了附加 PCD 依赖，[MdePkg.dec:1353](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdePkg/MdePkg.dec#L1353)给出同一 GUID。修正后先回放十份失败批次记录，再对照真实产物。保留原两项变量协议的真值表检查，要求三者同时满足；拒绝少项、OR 替换、异常表达式和错误文件类型。另逐项比对 BDS、变量驱动链接后的表达式，以及 PCD/HII 模块 PE 和优先顺序。没有更改上游版本或固件逻辑。
- 复测 [51898732623](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51898732623)，受测提交 [`945bc34ac430a61ebe91c7a44dbc548520bb236f`](https://github.com/1126188417/caihong-macos-8gb/commit/945bc34ac430a61ebe91c7a44dbc548520bb236f)。

**53 PASS / 0 FAIL / 0 SKIP**（含准备步骤），batch 作业 5 分 57 秒。核对运行日志及 JSON：第七轮的 47 行全部保留，10 份 FD 的完整 SHA-256、原有审计字段和输入锁定值逐项相同。注册驱动、变量服务、BDS 各自的 PE 摘要跨十组不变；应用 PE 共 4 种。两次运行均由分支推送触发，没有手动重复启动。

[复测唯一产物](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51898732623/artifacts/17893181826)保留 14 天，已核对 ZIP 目录与 GitHub 摘要。压缩包 8141 B，SHA-256 `53f4cf943da6b7e21dc2dc41ac51ff11893409e366b1901a4e2dec53713a7a33`。仅有脱敏 `batch-report.json`，67684 B，SHA-256 `0e95ffe8087f35a848cd43c66a00e8f4585b6f5fddd8275f017b91a0e6c3c36c`。`hardware_tested`、`android_image_built`、`xnu_built` 均为 false。

### 如何读报告

同一批次并行运行独立主机检查；共享源码、工具链及 BaseTools，原十个输出目录仍分开串行构建。新增 `boot registration`、`vendor synthetic`、`BDS host`、`boot sources`、`pre-menu signals` 和 `boot FV dependencies`。合成容器只在临时目录用作解析输入，不是设备启动镜像。未访问平板、私人备份或真实变量，未切槽、刷写、构建 XNU 或改变完整性验证。

[检查入口](https://github.com/1126188417/caihong-macos-8gb/blob/945bc34ac430a61ebe91c7a44dbc548520bb236f/tools/batch/round8.py) · [固件卷检查](https://github.com/1126188417/caihong-macos-8gb/blob/945bc34ac430a61ebe91c7a44dbc548520bb236f/tools/batch/fv_checks.py) · [BDS 模拟](https://github.com/1126188417/caihong-macos-8gb/blob/945bc34ac430a61ebe91c7a44dbc548520bb236f/tools/batch/bds_host.c)。在 JSON `results.<配置>.details.audit` 内查询 `boot`、`providers`、`apriori`、`serial_refs`、`usb`。`index` 从 0 起，空值表示不在优先列表。`depex` 是内部 FV 实际 DXE_DEPEX 的后缀表达式，非源码推演。下表 `+` 表示逻辑 AND。

| 角色 | FFS 文件 GUID | 链接后的依赖 | 位置（interactive / 其余） |
| --- | --- | --- | --- |
| VariableRuntimeDxe | `cbd2e4d5-7068-4ff5-b462-9822b4ad8d60` | PCD | 16 / 17 |
| BdsDxe | `6d33944a-ec75-4855-a54d-809c75241f6c` | PCD + HII String + HII Database + HII Config Routing + Variable Policy | 24 / 25 |
| UniXNUDxe | `29b950cf-586d-49ea-9d71-f88645ccdaf6` | Variable + VariableWrite + PCD | 不在 APRIORI |
| UniXNU | `9b665204-a133-47a2-9396-9e2b370a4e25` | 应用（FFS 0x09），无 DXE_DEPEX | 不在 APRIORI |

各组 PCD 驱动在索引 1，HiiDatabaseDxe 在 23 / 24，顺序均为 PCD → 变量服务 → HII → BDS。十组内层 FV 的 SerialIo 协议 GUID 都只命中 UniXNU 应用这一消费者；PadUsbLogDxe 和 USB Device GUID 均未命中。这里只扫描解压后的内层文件，不排除其他阶段动态提供协议。

[PCD 发布点](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/PCD/Dxe/Pcd.c#L141-L151)、[HII 库依赖](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiHiiServicesLib/UefiHiiServicesLib.inf#L44-L47)、[HII 发布点](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/HiiDatabaseDxe/HiiDatabaseEntry.c#L212-L226)、[Variable Policy 发布点](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/Variable/RuntimeDxe/VariableDxe.c#L788-L797)。BDS 和变量服务的 INF 虽写 TRUE，不能据此说链接后的驱动无依赖；优先列表可先排队，不能反向证明所有协议都就绪。注册驱动不在优先列表，必须特别核对三项依赖。注册驱动 PE 里有应用文件 GUID，不能证明 `ReadFile` 在真机成功。

## 从固件卷到菜单：哪些环节会阻断启动

以下引用全部锁定版本。`APRIORI` 为优先调度列表，`DEPEX` 为驱动依赖表达式；二者不是执行回执。

1. **变量服务与派发。** [板级列表](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Include/RamDiskDXE.inc#L22-L31)先列变量驱动，再列 BDS。DXE Core [优先排队](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Core/Dxe/Dispatcher/Dispatcher.c#L1422-L1447)，[完成派发后才转入 BDS](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Core/Dxe/DxeMain/DxeMain.c#L550-L594)。不能把 BdsDxe 入口安装协议等同于已经执行 `BdsEntry`。`PcdEmuVariableNvModeEnable=TRUE` 下，[变量初始化](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/Variable/RuntimeDxe/VariableDxe.c#L664-L700)不依赖 FVB/FTW；[写服务初始化](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/Variable/RuntimeDxe/VariableDxe.c#L407-L433)即使报错也可能继续尝试发布 VariableWrite，最后才[发布 Variable](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/Variable/RuntimeDxe/VariableDxe.c#L820-L841)。两 GUID 均满足也不能保证写入成功或跨重启持久化。
2. **定位应用与登记。** [UniXNUDxe.c:39–236](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Driver/UniXNUDxe/UniXNUDxe.c#L39-L236)用 PCD 指向的文件 GUID，先查自身 LoadedImage 的设备句柄，再枚举 FV2；`ReadFile` 命中还要能取到设备路径。首个命中却无路径就退出，不继续遍历。`BuildLoadOption` 写入 ACTIVE、描述、路径和 `unixnu:firmware`。从旧顺序中复用字节相同的选项，否则尝试新建 Boot####，随后把编号置于 BootOrder 首位并去掉该编号的旧副本。第二次写或缓冲区分配失败，不保证回滚第一次写入。八例只模拟入口与变量服务，查找函数为替身，未访问实际 EFI 变量。
3. **平台会先做别的事。** [平台库](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/Library/BootManagerLib/BootManager.c#L39-L169)在控制台前注册默认选项，之后尝试 GOP、启动图和按键回调，再调用[板级连接函数](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Library/PadRamDiskBootManagerLib/PadRamDiskBootManager.c#L19-L36)。因此早期标记可能在菜单绘制前就被覆盖，未证实实际重绘。第七轮提到的板级 `DeviceBootManagerPriorityBoot` 确实返回 NOT_FOUND，但实际 `PlatformBootManagerPriorityBoot` 自己检查 `EnterBootManager()`，不能据板级桩函数排除其他选项。
4. **等待和筛选。** [BDS 主流程](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/BdsDxe/BdsEntry.c#L1085-L1146)先 BdsWait，再处理热键、平台优先项、BootNext，最后常规顺序。[BmLoadOption](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiBootManagerLib/BmLoadOption.c#L1155-L1188)回读变量，转换失败项会被移出顺序；[BootBootOptions](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/BdsDxe/BdsEntry.c#L393-L439)只自动尝试 ACTIVE 且类别为 BOOT 的项。EFI 应用文件与 `LOAD_OPTION_CATEGORY_APP` 是两回事。模拟的 EFI_ABORTED 会继续尝试后项，不保证回 Arch。若最终无法启动，[平台失败路径](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/Library/BootManagerLib/BootManager.c#L202-L222)可请求延时后关机；不是已观察到的复位来源。
5. **装载到首帧。** [BmBoot.c](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiBootManagerLib/BmBoot.c#L2075-L2205)仍要取得文件缓冲区、LoadImage、传入可选数据并 StartImage。[应用入口](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Application/UniXNU/UniXNU.c#L29-L49)识别标记并调用 [UniXNURun](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Main.c#L65-L124)，还要连接设备、读取配置、注入驱动和 ACPI、[初始化 UI](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Ui.c#L648-L670)。[菜单](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Menu.c#L127-L162)先画框架，之后才创建菜单定时器。没看见菜单既不证明没进应用，也不能由 `menu-poll` 单独解释。

## 菜单前等待与无屏证据

- [配置](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/SiliciumPkg.dsc.inc#L81-L102)给出 `PcdPlatformBootTimeOut=3`、`PcdConInConnectOnDemand=TRUE`。[BDS](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/BdsDxe/BdsEntry.c#L766-L781)据此不设置标准热键支持位；[热键服务](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Library/UefiBootManagerLib/BmHotkey.c#L893-L918)在支持计数为零时返回 UNSUPPORTED。若变量路径如预期，事件为空，[BdsWait](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/BdsDxe/BdsEntry.c#L327-L365)调用三次 `Stall(1000000)`。模拟核对调用次数，不是实测三秒。
- 非空热键分支用 [BdsWaitForSingleEvent](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/BdsDxe/BdsEntry.c#L239-L265)，未检查 `SetTimer` 返回。注错时严格替身在未启动就等待的调用点以 **87** 退出，其他错误或超时均不能通过。正常计时、立即热键、无热键均作对照。**没有修改 BDS 或停用超时。**
- [CoreStall](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Core/Dxe/Misc/Stall.c#L25-L35) → [Metronome](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/EmbeddedPkg/MetronomeDxe/Metronome.c#L90) → [ArmArchTimerLib](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/ArmPkg/Library/ArmArchTimerLib/ArmArchTimerLib.c#L114-L125) 与 [TimerDxe](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/ArmPkg/Drivers/TimerDxe/TimerDxe.c#L318)均读系统计数器。事件丢失与计数器停止不能混为一谈。`menu-poll` 的 200 次预算也要求每次底层调用先返回。
- [UniXNU 日志](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Main.c#L14-L46)可尝试 SerialIo；但 [SimpleTextInOutSerial](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/EmbeddedPkg/SimpleTextInOutSerial/SimpleTextInOut.c#L722-L736)发布的是文本输入/输出及设备路径，不是 SerialIo。[RELEASE 串口库](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/SiliciumPkg.dsc.inc#L161-L167)选 Null，[写函数](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdePkg/Library/BaseSerialPortLibNull/BaseSerialPortLibNull.c#L51-L56)返回 0。状态码配置掩码为 0，内存 Logger 无已验证的独立外送通道。USB、串口外接收、看门狗归因、真实阶段均 **UNKNOWN**。未启用额外复位、日志导出或持久写入。

## 下一步只做一件事

在隔离主机把真实 `FindApplication`、模拟 FV2/设备路径、Boot#### 与 BootOrder 内存回读、`BmLoadOption` 解析和 `BootBootOptions` 串成一次端到端测试，停止在模拟 LoadImage 请求。用首个 FV 有文件但无路径、第二次写失败作为反例，区分“能登记”和“能被选中”。本轮没有把这些分立模拟冒充端到端启动。暂不要求重新采集备份，不做真机试启，完整 UEFI、XNU 入口和 macOS 桌面均未获本机证明。
