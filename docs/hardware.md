# OPD2404 · 8 GB + 256 GB 硬件与兼容性

以下是单台设备的历史快照。Arch 的运行树包含实验标记。内存、显示和分区数字可用[本地数据](evidence/README.md)复算，板级实选和运行状态不能从静态数字推定。

## 设备与设备树

- 型号 OnePlus Pad Pro，`oneplus,caihong`、`qcom,sm8650`，fastboot 产品代号 `pineapple`。历史 Arch 为 AArch64，内核 `7.3.0-g65fe223c56b8`，MemTotal 7,354,416 KiB。UEFI 版本字符串 `BOOT.MXF.2.1-01933-LANAI-1.78403.39`。
- [Osilvfe 的 Arch 设备树](https://github.com/Osilvfe/linux/blob/65fe223c56b8/arch/arm64/boot/dts/qcom/sm8650-oneplus-caihong.dts)与 [UniXNU 的板级 ADT 输入](https://github.com/breezeczz/UniXNU-caihong/blob/d573282f5314186a851854a41bdc681a821837d5/dts/opd2404.dts)用途不同。Android 平台 DTB 和 DTBO 的选择不能从生成的 Apple 设备树倒推。[合并脚本](https://github.com/breezeczz/UniXNU-caihong/blob/d573282f5314186a851854a41bdc681a821837d5/scripts/compose_pad_dtb.py#L52-L104)还需要版本匹配的基础树、覆盖表、两个实际索引和平台属性。
- 项目号 23927 匹配两组历史候选。依据一加公开的[早期板型](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8650/blob/0a4a245d2786bf25a9683cfc3839d6ee5b8562e4/kernel_platform/qcom/proprietary/devicetree/oplus/caihong-23926-pineapple-overlay-T0.dts)和[普通板型](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8650/blob/0a4a245d2786bf25a9683cfc3839d6ee5b8562e4/kernel_platform/qcom/proprietary/devicetree/oplus/caihong-23926-pineapple-overlay.dts)，候选 2 对应 EVB1/EVB3/T0，候选 6 对应 EVT/DVT/PVT/MP 多个阶段。10、14 属另一项目组。索引来自当时的表，其他固件可重新排序。
- [T0 充电配置](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8650/blob/0a4a245d2786bf25a9683cfc3839d6ee5b8562e4/kernel_platform/qcom/proprietary/devicetree/oplus/oplus_chg/oplus-chg-23926-T0.dtsi)和[普通配置](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8650/blob/0a4a245d2786bf25a9683cfc3839d6ee5b8562e4/kernel_platform/qcom/proprietary/devicetree/oplus/oplus_chg/oplus-chg-23926.dtsi#L204-L225)使用不同的电池认证器 Optiga / Maxim，电量可由共同的 ADSP 路径提供。两颗 SC8547A 是充电泵。正常电量、SoC 修订号和零售规格均不足以确定 PCB 阶段或选中索引。

## 内存与所有权

物理范围用左闭右开区间。历史 Arch 提供 13 段非空 RAM、32 个固定保留区。按[板级内存源文件](https://github.com/breezeczz/UniXNU-caihong/blob/d573282f5314186a851854a41bdc681a821837d5/firmware/Platforms/OnePlus/caihongPkg/Library/MemoryMapLib/MemoryMapLib.c#L67-L83)在启用捕获内存表时复算 DDR 部分。原表 53 项，排除 06 和 12 后候选 51 项，均无表内区间交叠。早期 15 个 SEC 描述符是另一个核对范围。

| 区间或条目 | 观察 | 解释 |
| --- | --- | --- |
| PadRam06 | `[0xD7C00000, 0xD8000000)` | 4 MiB 全部与 rmtfs 相交，Arch RAM 也没有覆盖。H6 将其归入固定冲突。候选已删除。 |
| PadRam07 | `[0xFC800000, 0xFF800000)` | H5 的 64 MiB 可复用 Gunyah CMA 从 `0xFB800000` 起，重合 48 MiB。候选仍含 07。另一启动环境是否占用此处待测。 |
| PadRam12 | `[0xA00000000, 0xC00000000)` | 从 Arch RAM 上界开始的 8 GiB，全部无覆盖，候选已删除。 |
| Display_Reserved | `[0xD5100000, 0xD7C00000)` | 固件表保留 43 MiB，Arch RAM 列出全段，无固定占用记录。无法据此分配。 |

| 高地址起点 | Arch 记录 MiB | 候选 MiB |
| --- | ---: | ---: |
| `0x880000000` | 763 | 759 |
| `0x8B0000000` | 159 | 95 |
| `0x8C0000000` | 5120 | 5120 |
| 合计 | 6042 | 5974 |

首尾跨度 6144 MiB，候选内部两段空洞为 9 和 161 MiB。Arch 与候选相差 68 MiB，不能直接增加到分配表。V12 在 Arch 观察到临时 initrd 区间 `[0xB6FFF000, 0xB7FFF000)`。这些值均不能替代目标 UEFI 在交接前后的内存表。

[Stage 1 核对方法](dxe.md)另行删除了 07。上表“候选”沿用 H6 定义，切勿当作最新 FD 的实际内存表。

## 屏幕、时钟与 SMMU

H5 的驱动绑定和启动参数指向 [CSOT NT36532](https://github.com/Osilvfe/linux/blob/65fe223c56b8/drivers/gpu/drm/panel/panel-novatek-nt36532.c)，双 DSI，每路 1500 × 2120，DSC 切片 750 × 20，复位 GPIO 133，DPU 10.0，KTZ8866 背光。Arch 桌面 3000 × 2120 @ 120 Hz。配置名中的 144 Hz 不是当时刷新率。未实读模组身份。

[一加显示树](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8650/blob/0a4a245d2786bf25a9683cfc3839d6ee5b8562e4/vendor/qcom/proprietary/display-devicetree/display/pineapple-sde-display.dtsi#L61-L71)明确声明 43 MiB 的 cont_splash_region，另一个 8 MiB 转储范围共享起点，不能累加。[上游布局](https://github.com/breezeczz/UniXNU-caihong/blob/d573282f5314186a851854a41bdc681a821837d5/package/PadDpuScanout.inc#L3-L11)中第二帧偏移 `0x1844000`、行距 9024、跨度 19,130,880 字节，末端剩余 513,536 字节。

| 首帧行距 B | 跨度 B | 帧间结果 |
| ---: | ---: | --- |
| 12000 | 25,440,000 | 剩 4,352 B |
| 12032 | 25,507,840 | 与第二帧重叠 63,488 B |

固定偏移下首帧行距至多 12002。按 4 字节对齐且每行至少 12000 字节时仅 12000 满足。12032 来自 Linux fb0，代入仅作反例。启动 GOP 的基址、像素格式、行距和释放时间均未确认。

- 显示流 `0x1c00 / 0x2` 与[厂商 SMMU 定义](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8650/blob/0a4a245d2786bf25a9683cfc3839d6ee5b8562e4/kernel_platform/qcom/proprietary/devicetree/qcom/msm-arm-smmu-pineapple.dtsi)和[交接代码](https://github.com/breezeczz/UniXNU-caihong/blob/d573282f5314186a851854a41bdc681a821837d5/package/PadDpuHandoff.inc)可对照。历史厂商树另见 `0x1c01`。主资源在 `0x15000000`，长度 1 MiB，另有 `0x151FE000` 起的 64 字节 TCU 资源。两者位于固件 2 MiB 区间内。不能据此认定整个映射有效、归属明确或实际交接成功。
- Arch 虚拟计时器报告 19.20 MHz，旧版内核参数为 19.2 MHz，对照版为 24 MHz，[共享 DTS](https://github.com/UniXNU/UniXNU-sm8550-common/blob/23b2049fcd9e30356161def84231334fb55ecca9/dts/sm8550.dtsi)仍为 19.2 MHz。必须先确认目标计时源和配置优先级。
- 对照版 `d573282` 有背光、GPU 和 SMMU 依赖选择变化。H5 对比显示 firmware、dts 树及关键 UFS 几何文件未解决 8+256 限制。不能从外部范围槽位增加推断物理内存增加。

## UFS 与现有系统

LUN 0 为 490,446,848 个 512 B 扇区，即 251,108,786,176 B 或 233.86328125 GiB。以 4096 B 逻辑块计，共 61,305,856 块。以下为历史只读观测，LBA 含首尾，未核验原始 GPT。

| 已有对象 | LBA 区间 | 含义 |
| --- | --- | --- |
| sda1–12 | 6–99051 | 已分配，连续 |
| sda13 | 99052–3769067 | super，14 GiB |
| sda14 | 3769068–61305850 | userdata，Arch ext4 根文件系统 |

[直连 UFS 常量](https://github.com/breezeczz/UniXNU-caihong/blob/d573282f5314186a851854a41bdc681a821837d5/package/DirectUfsData.inc#L3-L6)和[载荷检查](https://github.com/breezeczz/UniXNU-caihong/blob/d573282f5314186a851854a41bdc681a821837d5/scripts/build_pad_storage_payload.py#L959-L1020)存在四个独立约束。

1. 1 + 17 + 82 GiB 的总量小于整盘。上游 README 的 300 GiB 示例则超过整盘。
2. 固定末块 123,785,983 大于本机末块 61,305,855，超出 62,480,128 块，即 255,918,604,288 字节。
3. 14 个现有分区之间没有空洞，盘首 6 块、盘尾 5 块不计作可用空间。ext4 内部剩余容量不能视为未分配 LBA。
4. `build_direct` 还要求捕获的高地址跨度为 14 GiB，本机为 6 GiB。该条件只针对这条直连构建路径，不能当成通用 macOS 最低内存需求。

清空 Arch 也不能解决第 2、4 项。此档案没有可执行的分区计划。

[回到首页](../README.md) · [接手指引](../RESUME.md)
