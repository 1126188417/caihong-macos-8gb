# 菜单前显示检查 · 2026-12-26

[运行 51877807068](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51877807068) · [测试提交 4a2ce1a](https://github.com/1126188417/caihong-macos-8gb/commit/4a2ce1af486e8bc12be3b41bf2713ff0972ec05f) · 北京时间 09:30:34 至 09:35:19，含准备步骤 33 项通过。新增 early-gop 变体相对 reset 的 SimpleFb PE 摘要不同，Timer 与复位探针 PE 摘要相同。

<details>
<summary>展开本轮日志摘要，固件摘要截取前 12 位</summary>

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
interactive PASS 50 DDR / timer>simplefb / f49282be85cd
reset PASS 50 DDR / timer>probe>simplefb / f02cf5d3ada5
watch PASS 50 DDR / timer>probe>simplefb / d6d857326780
display PASS 50 DDR / timer>probe>simplefb / cbd0116ae354
keep PASS 50 DDR / timer>probe>simplefb / 93480528c60a
alpha PASS 50 DDR / timer>probe>simplefb / e1aa0b3065bf
early-gop PASS SimpleFb changed; timer + reset probe match / ed16258230d3
```

</details>

## 平板回执

机主使用[固定版只读脚本](https://github.com/1126188417/caihong-macos-8gb/blob/ba6b069575842c9eb54c1e350486d44e70abe5a5/tools/check_boot_display.py)校验后运行。实时 Arch 设备树的根和 chosen 直接子节点中未找到 simple-framebuffer。当前 fb0 为 3000 × 2120、32 bpp、行距 12032 B。该次检查未执行实验固件。

每行有 3000 个可见像素，32 bpp 对应 4 B/像素。该内核 [MSM 的 dumb buffer 分配路径](https://github.com/Osilvfe/linux/blob/65fe223c56b8c346bc9d0837f0c4a1a0781fc9ea/drivers/gpu/drm/msm/msm_gem.c#L678-L705)采用 32 像素对齐，[DRM 按给定对齐量向上取整](https://github.com/Osilvfe/linux/blob/65fe223c56b8c346bc9d0837f0c4a1a0781fc9ea/drivers/gpu/drm/drm_dumb_buffers.c#L63-L89)。按这个规则，3000 → 3008，3008 × 4 = 12032。数值吻合，但没有跟踪本次 fb0 的具体分配调用。不能从桌面行距推断 ABL 或 GOP 行距，不改 12000 B 的实验设置。

### 历史 DTB 复核

从 [v2026.12](https://github.com/1126188417/caihong-linux-rootfs/releases/tag/v2026.12) 的 userdata 启动镜像提取 DTB，与 [Stage 1 运行](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51623081461)的摘要一致。镜像 SHA-256 为 `11a3256ac5846bc0c8cbf7be4c49b7e49dd31805f90ac655d8a8550b052c8aa8`，DTB 为 `0938ffec2c5b871dbc80515a05cdbad36a7644e58ac58a8876b31972eb61076f`。完整反编译文本含面板标识 `csot,ppc100hb1-1`，未发现 simple-framebuffer、splash 字样或字面地址 0xd5100000。此处检查静态输入，不能证明引导器未作运行时修改，也不能证明硬件当时关闭。上游 SimpleFb 另从内存表获取基址，不以出现该设备树节点为必要条件。

## 为什么另做一组

[上游探针](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Drivers/PadProbeResetDxe/PadProbeResetDxe.c#L1787-L1804)在 PrepareWatchedHandoff 内调用 RunPanelPattern。旧 Stage 1 菜单只有 reset 和 tools。显示驱动注册、进入菜单和交接内核是三个不同的时点。编译 alpha 无法证明旧菜单会调用这个图样。

early-gop 与 reset 用相同开关。只在这组编译的临时 [SimpleFb 源码](https://github.com/Project-Silicium/Mu-Silicium/blob/fb4efb37b4ac289ce83ad94c7acb73defb87955c/Silicon/Silicium/SiliciumPkg/Drivers/SimpleFbDxe/SimpleFb.c#L258-L306)中，在安装 GOP 后传入真实注册状态。若注册成功，模式结构完整，且基址、帧长、分辨率、格式和行距均符合指定档案，调用 GOP Blt 在中心画青、品红、黄三块，各 400 × 280。任一绘制调用失败即停止。没有增加延时、复位、直接物理地址写操作、存储调用或寄存器读写。绘制经 GOP 进行，未在平板执行。

- [17 项主机用例](../tools/batch/test_early.c)覆盖 13 个不绘制输入，3 个绘制中断点和 1 个成功路径。模拟回调核对坐标、颜色、边界与调用次数。
- [额外的本地注册测试](../tests/check_gop_registration.py)使用固定源码中的 RegisterFrameBuffer 函数体及模拟服务，执行 6 条路径，不计入 Actions 行数。若将断言设为非致命，上游注册失败分支也可能返回 EFI_SUCCESS。新标记单独核对原始注册状态，此时绘制次数为零。没有证据表明真机曾触发该错误。
- 复核注册测试需固定版本的 SimpleFb.c、GCC、Python 3.11+ 和 PyYAML。执行 `python3 -I -B tests/check_gop_registration.py /path/to/SimpleFb.c`。源文件摘要不匹配时会停止。
- [固件差异检查](../tools/batch/early.py)比较固件卷内 SimpleFb、Timer 与复位探针的 PE 摘要。即使三色标记成功显示，也只能说明该时刻有可见绘制，无法证明菜单或 XNU 启动。若未见标记，仍可能是被覆盖、显示链关闭、驱动未执行或模式条件不符合。

## 边界

仅生成离线报告，不打包新启动镜像。保留 Arch、B 槽及分区原样。后续需要能够在屏幕不亮时独立记录进度的观测方式，不能用一次黑屏判定执行位置。

[合并测试](batch.md) · [前一轮](combined-8gb.md) · [首页](../README.md)
