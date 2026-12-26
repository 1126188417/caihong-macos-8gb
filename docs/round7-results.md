# 第七轮 · 定时器静默、启动路径与显示证据

[受测提交](https://github.com/1126188417/caihong-macos-8gb/commit/ae8277f7d445ac7422a945f6fa69db2f705f4899) · [运行记录](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51895684976) · [前一轮](round6-results.md)

2026-12-26 · batch 作业 6 分 59 秒，47 PASS，0 FAIL，0 SKIP。10 组固件均通过。menu-poll 的 FD SHA256 前缀为 1af25c79d4d9，应用 PE 改变，完整 APRIORI 与三个控制 PE 和第九组一致。三个菜单版本的 SEC、DXE Core、PadInitrd 与 DarwinBoot 摘要一致。唯一报告压缩包 6763 字节。没有生成 Android 镜像或执行真机启动。

## 事件送不到时，程序能否退出

第九组 menu-guard 处理服务明确报错的情况。第十组 menu-poll 在临时副本里把主菜单和工具菜单共用的等待换成 [CaihongPoll](../tools/batch/poll.inc)。每次最多检查 200 轮，每轮先检查定时器，有键盘时再检查输入。没有就绪事件则请求延时 5000 微秒。预算耗尽时沿用第六轮清理和无效索引路径，不选择默认项。

这个上限只约束**单次静默等待**。它不限制菜单总时长，不处理持续误报按键，不能保证底层调用返回。200 次延时请求合计 1 秒，不代表真机上精确 1 秒，也没有证明启动失败后会回到 Arch。轮询会改变 CPU 占用、调度时机与功耗，仅作离线候选。

[模拟入口](../tools/batch/round7.py)直接编译候选菜单循环。图形、文本、无显示三种模式，倒计时开启或关闭，各跑 [9 种事件序列](../tools/batch/poll_main.inc)。包括正常、启动即静默、3 次心跳后丢失、检查出错、延时出错、最后一次检查才到达、仅键盘、按键后静默、键盘事件检查出错。测试验证取消、关闭次数和返回索引。主机模拟使用短倒计时，没有完整运行固件。

## 为什么复位不能单独证明进度

- 菜单周期事件与 [PadProbeResetDxe 的相对定时器](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadProbeResetDxe/PadProbeResetDxe.c#L1996-L2011) 都调用 SetTimer。[DXE Core](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Core/Dxe/Event/Timer.c#L236-L285) 把它们放进同一套计时队列。两个事件可以同时受影响。
- [CoreStall](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Core/Dxe/Misc/Stall.c#L25-L105) 调用节拍服务。[Metronome](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/EmbeddedPkg/MetronomeDxe/Metronome.c#L80-L92) 调用 MicroSecondDelay。按[平台库配置](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/SiliciumPkg.dsc.inc#L151)，[延时循环](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/ArmPkg/Library/ArmArchTimerLib/ArmArchTimerLib.c#L114-L125) 和 [TimerDxe](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/ArmPkg/Drivers/TimerDxe/TimerDxe.c#L318-L333) 都读系统计数器。事件投递失效时轮询可能有效，计数器本身停止时仍可能挂住。
- 未建立独立的黑屏观测通道。未启用 USB 日志，没有用存储写入记录阶段，也没有改复位时间。

## 从 SEC 到菜单，哪些环节仍需验证

1. [SEC](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/Sec/Sec.c#L136-L148) 解压固件卷后尝试载入 DXE Core。检查 TE、PE 和驱动优先清单无法证明这些操作在真机成功。
2. [UniXNUDxe](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Driver/UniXNUDxe/UniXNUDxe.c#L139-L230) 要找到应用、复用或注册 Boot 选项并更新 BootOrder。应用已编入固件仍可能在注册阶段失败。平台配置中 PcdEmuVariableNvModeEnable 为 TRUE，不能把变量请求当成实际 UFS 写入证据。
3. [板级启动管理库](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Library/PadRamDiskBootManagerLib/PadRamDiskBootManager.c) 在控制台阶段后连接设备，优先启动回调返回 EFI_NOT_FOUND。[BDS](https://github.com/microsoft/mu_basecore/blob/64f478939955e45faa632c160ae2a75a5ff7ef7f/MdeModulePkg/Universal/BdsDxe/BdsEntry.c#L387-L433) 还要选择并尝试启动有效选项。应用返回 EFI_ABORTED 后的走向未经实机验证。
4. 旧实验菜单只有 reset 与 tools。XNU 交接还需要内核入口及有效载荷。6 GiB 候选扣除 9 和 161 MiB 后剩 5974 MiB，低地址候选 113377280 字节不计入已采纳内存。原版直连布局的末端、连续空间和 RAM 跨度要求仍不满足。保留 Arch。

## 只读核对已有备份

[工具](../tools/vendor_display.py) 在普通用户权限下核对用户另行提供的 ZIP SHA256 与固定 vendor DTB 摘要，读取 vendor_boot_a 和 dtbo_a。只解析此前识别的 base 4 与四组候选覆盖层。运行时选择未知。没有 fdtoverlay 时只报告基础树。覆盖层在临时目录中合成并清理，不需要联网或访问块设备。输出包含显示几何、状态和相关内存范围。请勿发送 ZIP、原始设备树或命令行。

在含 dtc 和 fdtoverlay 的主机上运行 `python3 -I -B tests/check_vendor_display.py` 可复核[本地合成测试](../tests/check_vendor_display.py)。该测试独立于 Actions 计数，覆盖整包哈希拒绝、六棵基础树、四个候选覆盖层、显示引用和命令行过滤。没有读取用户真实备份。即使字段一致也不能证明引导器修订后的实时扫描参数。

## 单独复核启动项注册

[主机测试](../tests/check_registration.py) 固定 UniXNU 429d337 的 UniXNUDxe.c 摘要，只提取 UniXNUDxeEntry 函数体，与[进程内模拟服务](../tests/registration_host.c)一起编译。运行 `python3 -I -B tests/check_registration.py /path/to/UniXNUDxe.c`。本地 8 例通过，独立于 GitHub 合并任务。

| 模拟条件 | 启动项写入请求次数 | BootOrder 写入请求次数 | 结果 |
| --- | ---: | ---: | --- |
| 首次登记或已有其他条目 | 1 | 1 | 成功，保留其他条目的相对顺序 |
| 已有匹配条目 | 0 | 1 | 成功，将该条目移到首位 |
| 找不到应用或无法生成选项 | 0 | 0 | 返回错误 |
| 启动项登记失败 | 1 | 0 | 返回错误 |
| 顺序缓冲区申请失败 | 1 | 0 | 返回错误 |
| BootOrder 更新失败 | 1 | 1 | 返回错误 |

仅证明程序发出何种调用。即使模拟的启动项登记成功，后续分配或 BootOrder 更新仍可能失败，不能据此推断菜单已启动。模拟未覆盖实际变量存储、BDS 调度、设备路径匹配或内存回收。

## 后续判断

优先核对备份中的显示几何与内存范围，再决定是否需要运行时字段。若没有显示节点或候选存在分歧，记录未知。下一轮可在同一个合并工作流中加入上述两项本地测试，核查应用注册驱动及 BDS 相关模块的实际收录、协议依赖和变量服务就绪条件。当前不建议实机启动。

<details>
<summary>47 项 Actions 日志摘要</summary>

```text
archive PASS H6 memory, display and storage arithmetic
Unicorn PASS Shared Unicorn 2.1.4
v14 PASS Synthetic ARM64 only
v15 PASS Synthetic ARM64 only
v16 PASS Synthetic ARM64 only
v18 PASS Synthetic ARM64 only
v21 PASS Synthetic ARM64 only
syntax PASS Pinned workflow, Python and Bash parsed
fetch PASS Source pins checked
overlay PASS 8GB Stage 1 memory map
bounded PASS 16,044 synthetic cases + negative controls
tools PASS Shared BaseTools
shim PASS BootShim assembled
probe preflight PASS 5 probe profiles + 3 invalid combinations
DDR vs Arch PASS 50 entries, 21 ranges and 3 negative controls
DXE host PASS 10 probe scenarios; 90 s timer; GOP BGRX 3000 x 2120, 12000 B/row
menu reset PASS Default menu action = cold reset at 60 s if reached
upstream PASS Pinned comparison source only
shared DTS PASS Pinned DTS include
source diff PASS Firmware + board DTS identical; kernel clock argument 19.2 -> 24 MHz
UFS rejection PASS BLOCKED as expected: 2 endpoints, occupied userdata, no triple, 14 vs 6 GiB
scanout PASS Both DPU sources require 25440000 B; 12032 B/row overlaps by 63488 B
generated ADT PASS 2 ADT profiles / 5974 MiB / outside test 113377280 B
historical DTB PASS simplefb=0 splash_node=0 splash_text=0 base_token=0 panel=1
GOP mock PASS 17 GOP cases: 13 no-draw, 3 stop-on-error, 1 three-color mark
menu path PASS Historical menu has no kernel entry; alpha call is in watched handoff
GOP registration PASS 6 mocked registration paths
menu simulation PASS 96 cases / graphics clear erases center / 12 and 36 s headless mock
silent timer PASS 54 host cases / silence, late loss, keys, errors, last poll
reset evidence PASS Menu + reset share EFI timer service / no independent progress proof
handoff limits PASS 5974 MiB host only / data endpoint exceeds disk by 255918604288 B
timer faults PASS Upstream unarmed wait trapped; 54 guarded cases / both index guards
USB dependencies PASS USB consumer gated off / AdvancedLogger DXE Core install site / runtime UNKNOWN
frame bounds PASS 12032: +67840 B vs GOP, 63488 B into DPU tail; early stride UNKNOWN
interactive PASS 50 DDR / timer>simplefb / f49282be85cd
reset PASS 50 DDR / timer>probe>simplefb / f02cf5d3ada5
watch PASS 50 DDR / timer>probe>simplefb / d6d857326780
display PASS 50 DDR / timer>probe>simplefb / cbd0116ae354
keep PASS 50 DDR / timer>probe>simplefb / 93480528c60a
alpha PASS 50 DDR / timer>probe>simplefb / e1aa0b3065bf
early-gop PASS SimpleFb changed; timer + reset probe match / ed16258230d3
menu-marker PASS UniXNU PE changed; timer + probe + SimpleFb unchanged / d2aadb0d86ff
USB inventory PASS 8 FVs / no PadUsbLogDxe / USB device protocol GUID hits 0
menu-guard PASS UniXNU PE changed; APRIORI + 3 control PEs match / 4393975ba69c
menu-poll PASS UniXNU PE changed; APRIORI + 3 control PEs match / 1af25c79d4d9
boot components PASS 10 FVs / SEC, DXE Core, PadInitrd, Darwin stable across 3 menu builds
protocol inventory PASS 9 FVs / logger GUID in DXE core, menu plugin present / no USB GUID
```

</details>
