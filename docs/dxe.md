# 8 GB 启动进度与显示检查

**当前目标是确定执行位置和首帧参数。** [作者答复](https://github.com/breezeczz/UniXNU-caihong/issues/2#issuecomment-7908470831)只确认 16 GB + 512 GB 真机验证，并说明 14 GiB 跨度来自开发机。8 GB 需要对照原厂 FDT。本仓库的 Arch 记录无法代替这份证据。

## 本轮结果 · 2026-12-25

[运行 51689948067](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51689948067) 对应[提交 a887f0a](https://github.com/1126188417/caihong-macos-8gb/commit/a887f0a64b2a22d3b8d3779b6cdba8004925e817)。4 分 53 秒，23 项通过，包含准备步骤。六份固件均收录 SimpleFb，五份启用探针的固件均将它排在定时器之后、SimpleFb 之前。原始 reset 模拟中，定时器可以独立于 GOP 就绪状态工作。不能仅凭重启推断显示是否正常。

<details>
<summary>查看本轮日志摘要，固件 SHA-256 仅列前 12 位</summary>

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
interactive PASS 50 DDR / timer>simplefb / f49282be85cd
reset PASS 50 DDR / timer>probe>simplefb / f02cf5d3ada5
watch PASS 50 DDR / timer>probe>simplefb / d6d857326780
display PASS 50 DDR / timer>probe>simplefb / cbd0116ae354
keep PASS 50 DDR / timer>probe>simplefb / 93480528c60a
alpha PASS 50 DDR / timer>probe>simplefb / e1aa0b3065bf
```

</details>

## 黑屏后重启能说明什么

历史试启中，交互版 v2 黑屏，复位探针 v2 黑屏后自动重启。两个不同阶段都可能发起冷重启。即使看到一次自动重启，也不能判断是哪段代码执行的。没有保留的实测时序，不能给历史试启补上假设的秒数。

| 条件 | 代码行为 | 限制 |
| --- | --- | --- |
| 原始 reset 探针完成定时器注册 | 90 秒相对定时器。触发后请求 PSCI 复位，若返回再调用 EFI 冷复位 | 从注册时开始，和电脑发送镜像的时间点不同。退出启动服务会取消定时器 |
| 加载旧实验菜单且倒计时正常 | 菜单默认 60 秒，默认项为 reset。菜单超时后可走 EFI 冷复位 | 从菜单开始计算。未确认真机读取了这份配置，手动输入、事件失败或界面阻塞会改变结果 |
| 定时器已设好，但 ReadyToBoot 未注册或找不到 GOP | 原始探针仍可在超时后请求复位 | 黑屏不意味着定时器没有工作。定时器也不能证明菜单已经出现 |

[历史菜单模板](../.github/workflows/caihong-8gb-stage1-bootimg.yml) · [探针](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadProbeResetDxe/PadProbeResetDxe.c) · [菜单倒计时](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Menu.c) · [重启动作](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Boot.c)

## 主机测试的边界

[检查程序](../tools/batch/diagnostics.py)按哈希核对两份 C 源码，将默认探针经过预处理后与 SimpleFb 的取参数和设置模式函数编进[主机测试](../tools/batch/dxe_host.c)。模拟服务只记录调用，不连接硬件。主动让模拟的 PSCI 调用返回以测试备用路径。10 种情况包括正常触发、无定时器协议、创建事件失败、退出事件注册失败、设置定时器失败、就绪事件注册失败、无 GOP、退出启动服务、无模式及无模式信息。

[固件检查](../tools/batch/fv_checks.py)从六份 FD 内部提取 DXE APRIORI 清单，核对定时器、探针和 SimpleFb 的相对次序及其 ARM64 PE 映像。清单顺序只代表调度意图。不能据此推断实际调用成功。主机测试不执行编译出的 ARM64 固件，也不模拟显示控制器、背光、中断或真实复位。

## 显示链与内存

[SimpleFb 固定版本](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/Drivers/SimpleFbDxe/SimpleFb.c)从内存表取显示区起点，再用板级配置填充模式，未从面板读回实际行距。按当前 8 GB 覆盖表，基址为 `0xD5100000`，每行 3,000 像素，2,120 行，BGRX 每像素 4 字节，每行 12,000 字节，共 25,440,000 字节。Arch 桌面行距 12,032 字节。两者相差 32 字节，不能用桌面的数值直接修改启动参数。单帧均放得下，潜在双帧重叠是[另一项约束](hardware.md)。

归档 53 项 DDR 去掉 06、07、12 后核对 50 项名字、基址和大小。对其中 21 项逐个检查 Arch RAM 覆盖、固定保留区和记录中的动态 CMA 位置。分别恢复三个已排除区间，要求检查能发现冲突。这不代表 21 项都是空闲内存，显示区必须继续保留。原厂 FDT、实时 EFI 内存表、硬件扫描地址仍缺少独立证据。

## 可选的 Arch 只读检查

下载 [check_boot_display.py](../tools/check_boot_display.py) 后在它所在的目录运行 `python3 -I -B check_boot_display.py`。不需要 sudo。仅在 Arch 的实时设备树根与 chosen 直接子节点查找 simple-framebuffer，另读 fb0 的公开参数。不读取内存、分区、序列号或原始日志。用 `python3 -I -B tests/check_boot_display.py` 可在仓库根目录执行合成样本测试。

- 有启用节点时，先比对范围、行距、像素格式和来源。范围不一致时保留现状。设备树声明仍可能与实际正在扫描的帧不同。
- 空列表只说明本次树在所查位置没有记录。请勿反复重启或把 fb0 行距当作启动证据。
- 下一次真机实验应先有能唯一识别执行阶段的可核验信号及恢复路径。显示、看门狗和系统启动不要同时改动。保持 Arch 和分区原样。

[返回首页](../README.md) · [合并测试](batch.md)
