# caihong-macos-8gb

一加平板 Pro OPD2404（caihong，8 GB + 256 GB）离线移植实验，基于 [UniXNU-caihong](https://github.com/breezeczz/UniXNU-caihong/tree/d6e55af82d1837190fa1b8ce22e22ba328f6c66d)。

**尚未验证完整 UEFI 或 macOS 真机启动。当前没有可刷入的镜像。** 保留现有系统和槽位。原版直连 UFS 的固定 Data 末端超出 256 GB 设备容量，不能套用原版分区布局。

## 2026-12-20 编译记录

| 阶段 | 已验证 | 范围 |
| --- | --- | --- |
| [XNU 严格预链接](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50561694594) | ARM64 内核和 26C5035r KernelCache，所选组件未解析引用和占位函数均为零 | CI 校验了公开测试用的签名头，未验证完整系统卷。上游仍报告 `loadable=false` 和 `runtime_qualified=false` |
| [加载器解析](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50568092263) | 主机运行上一版 DarwinBoot 解析逻辑，读取真实预链接内核的 10 个段和合成 ADT | 6 GiB 模拟窗口的连续需求为 260,259,840 字节，额外模拟 208 MiB 负载后为 478,363,648 字节 |
| [8 GB UEFI 编译和固件卷检查](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50569864138) | [b54b209](https://github.com/1126188417/caihong-macos-8gb/commit/b54b209325667870e29e526f619320634c5a3bc7) 编译了 4 MiB AARCH64 固件，核对 15 个 SEC 描述符和 3 个嵌入模块 | 使用上一行的两组布局大小。主机模拟 EFI 服务，保留复位探针，关闭 UFS 启动和探测，未导出固件 |

本次编译记录中的 DarwinBoot 为 27,648 字节，SHA256 为 `4a94226e26955801a40e2a18ad0b3c0cf28fe6f2011e8e816faf030ad50f6ab6`。这是本次运行的记录，后续构建需重新核验。

## 内存模型与复测

[离线工作流](.github/workflows/caihong-8gb-bounded.yml) 在 main 分支修改该工作流文件时自动运行，也可手动运行。它在临时目录中检出固定版本的公开依赖，应用板级补丁，编译并测试修改后的分配代码，再用 EDK II 编译固件并检查内嵌模块。无需设备备份或密钥。

- 合成设备树的高地址范围为 `[0x880000000, 0xa00000000)`，排除表和窗口外内存表各有 64 个槽。旧的固定 4 GiB 设备树不满足新入口条件。
- 加载器从 6 GiB 起按 512 MiB 递减到 4 GiB，要求窗口不超出高地址范围，启动区连续，预留空间充足。成功后回填实际窗口大小。没有满足条件的候选则停止。
- 16,044 个合成场景中有两次预期拒绝，均在附加负载组。样本由确定性测试生成，不代表真机成功概率。
- 早期独立测试见 [XNU 排除表检查](tests/check_window.py) 和 [碎片模拟](tests/check_fragmentation.py)。最新固件的回归测试位于工作流的 `bounded-loader` 步骤。

## 下一次从这里继续

1. 将新分配代码和本次重新构建的 XNU 放进同一轮主机测试，核对生成的 ADT、实际分配结果、交接参数与最终 EFI 映射。验证内存表在取图和退出启动服务之间变化时的行为。
2. 独立核对 SMMU 寄存器范围、显示路径、复位与故障退出。当前模拟无法确认真实硬件状态。
3. 在独立的离线模型中评估 256 GB 存储布局和系统卷输入。现有引导分区备份不含用户数据。保持直接存储和 Data 挂载关闭。

仓库只保存代码和测试说明。不要提交设备备份、设备身份信息、私钥或系统镜像。
