# 第五轮 · 区分显示驱动与菜单阶段

[运行记录](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51891154150) · [受测代码](https://github.com/1126188417/caihong-macos-8gb/commit/3902c4371badb3f551f177b7b1a7e4fdc068f8b3) · [重跑方式](batch.md)

37 项全部通过，用时 4 分 36 秒。第八组 UniXNU 应用摘要发生变化，定时器、复位探针和 SimpleFb 的位置与摘要均与第七组一致。仅上传 4832 字节的报告压缩包。无真机测试。

## 为什么改成两处标记

[Ui.c](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Ui.c) 在横竖屏图形布局都会先用背景色填满屏幕。若绘图生效，菜单可抹掉 [early-gop](early-gop.md) 留在中央的青、品红、黄三色块。即使程序顺利执行，肉眼也可能错过第一处。

第八组沿用 early-gop 的显示驱动。在 [Menu.c](https://github.com/UniXNU/UniXNU/blob/429d337ca53c8f88759710c4daf35bd6ff502f5f/package/UniXNUPkg/Library/UniXNULib/Menu.c) 首次绘制框架、条目与状态后，图形模式会尝试在左上角再画三块同色矩形，每块 112 × 64，起点 (48, 48)。未添加延时。两处都沿用 3000 × 2120、BGRX、每行 12000 字节等限制。Arch 当前 fb0 的 12032 字节行距无法推定早期 GOP 行距。

| 将来若有实机画面 | 可以支持的判断 |
| --- | --- |
| 只看到中央色块 | 支持早期绘图生效。可能未到菜单，也可能菜单没有可用的图形输出 |
| 看到左上角色块 | 支持执行到图形菜单首次绘制之后。不能证明 XNU 已启动 |
| 两处都没看到 | 无法定位停在哪一步。不能排除短暂出现、后续重绘、绘图失败或扫描配置不匹配 |

## 测试覆盖范围

- [主机模拟](../tools/batch/menu_host.c) 编译固定版本的 UniXNUMenuRun 和 FillRect。事件、按键、绘图协议与时钟由主机模拟，只复现框架的整屏清除，不模拟完整菜单合成或真实面板。
- 带与不带第二处标记 × 图形、文本、无显示 × 12、36 秒 × 正常、事件创建失败、定时器设置失败、等待失败、按键、丢失 GOP、行距不符、填色失败，共 96 例。另跑 [6 个注册场景](../tests/check_gop_registration.py)。
- 无输入且事件正常时，无显示路径也能倒计时返回默认项。模拟按 k 后取消倒计时，再按回车选中另一项。创建事件失败会提前返回，等待失败会退出循环。上游没有检查 SetTimer 返回值，模拟在该场景主动让等待报错以免挂住，真机仍可能卡在等待中。
- 12、36 秒仅是模拟输入。固件原有菜单 60 秒和复位探针 90 秒设置未改。仅凭重启耗时无法确定具体回调或证明菜单已运行。
- [编译与对照](../tools/batch/menu_probe.py) 在临时源码副本改动后恢复，比较两份固件中 UniXNU 应用的 PE 摘要，并对照定时器、复位探针、SimpleFb 的 PE 摘要与 APRIORI 位置。静态顺序不能证明运行时调度。

## 黑屏时能否直接从 USB 收到进度

8 份固件均没有 PadUsbLogDxe，包含 USB Device 协议 GUID 的内层文件数为 0。不能假设 Windows 能接收这些固件的启动进度。

[板级日志驱动](https://github.com/breezeczz/UniXNU-caihong/tree/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadUsbLogDxe) 依赖高级日志与 USB 设备协议，涉及导出日志和复位。本轮只对解压后的内层固件卷做[静态检查](../tools/batch/fv_checks.py)，没有启用日志导出。GUID 检索不能判断其他启动阶段是否动态提供协议，也没有测试 USB 枚举。

下一步优先确认独立于屏幕的观测途径。若使用 USB，先确认协议提供者、依赖和初始化次序，再考虑仅发送固定阶段编号，避免导出原始日志或引入额外复位。保留 Arch，不用本轮报告尝试启动。

<details>
<summary>查看 37 项日志摘要</summary>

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
interactive PASS 50 DDR / timer>simplefb / f49282be85cd
reset PASS 50 DDR / timer>probe>simplefb / f02cf5d3ada5
watch PASS 50 DDR / timer>probe>simplefb / d6d857326780
display PASS 50 DDR / timer>probe>simplefb / cbd0116ae354
keep PASS 50 DDR / timer>probe>simplefb / 93480528c60a
alpha PASS 50 DDR / timer>probe>simplefb / e1aa0b3065bf
early-gop PASS SimpleFb changed; timer + reset probe match / ed16258230d3
menu-marker PASS UniXNU PE changed; timer + probe + SimpleFb unchanged / d2aadb0d86ff
USB inventory PASS 8 FVs / no PadUsbLogDxe / USB device protocol GUID hits 0
```

</details>
