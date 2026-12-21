# 构建记录与版本索引

截至 2026-12-21，本仓库有 20 次 Actions 运行，16 次通过、4 次停止，均为第 1 次尝试。时间为 2026 年北京时间，精确到分钟。点击运行编号查看历史作业，点击提交查看**该次实际工作流**。日志和产物可能过期，故另存[运行元数据与产物摘要](evidence/ci.json)。这些记录不包含固件或内核文件。

| 时间 | 运行编号 | 提交 | 状态 | 检查范围或停点 |
| --- | --- | --- | --- | --- |
| 12-19 13:32 | [50449401223](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50449401223) | [`71a45cb7`](https://github.com/1126188417/caihong-macos-8gb/blob/71a45cb7d95fa8ee7b65b78f3129527b51b47f35/.github/workflows/caihong-arm64-v3.yml) | 通过 | V3 · ARM64 内存表和 BootShim，QEMU 与主机结果一致 |
| 12-19 13:45 | [50450557876](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50450557876) | [`c980b421`](https://github.com/1126188417/caihong-macos-8gb/blob/c980b421d6da491e5738a28648456236d2b13fdf/.github/workflows/caihong-uefi-v4.yml) | **停止** | V4 · Mu_Basecore 缺 MIPI Sys-T 目录，EDK II 元数据阶段停止 |
| 12-19 13:53 | [50451261580](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50451261580) | [`245af3ab`](https://github.com/1126188417/caihong-macos-8gb/blob/245af3abcec3f1a0a956d0558a07bf11475abac3/.github/workflows/caihong-uefi-v4.yml) | 通过 | V4.1 · 补齐依赖后编译 4 MiB AArch64 固件 |
| 12-19 15:17 | [50458929692](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50458929692) | [`5e045918`](https://github.com/1126188417/caihong-macos-8gb/blob/5e04591841d6287fca26ec8e997b2aff5db2c050/.github/workflows/caihong-uefi-v5.yml) | 通过 | V5 · 固件卷、SEC 描述符、嵌入模块复核 |
| 12-19 21:45 | [50494720713](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50494720713) | [`c674c443`](https://github.com/1126188417/caihong-macos-8gb/blob/c674c443fc5bf949ddad7048a877b387e2a24801/.github/workflows/caihong-v14.yml) | 通过 | V14 · 复制模拟，未交接 |
| 12-19 21:52 | [50495446653](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50495446653) | [`87d6563c`](https://github.com/1126188417/caihong-macos-8gb/blob/87d6563c9bdf6a5caf06d1593cfdcdabc0059bbe/.github/workflows/caihong-v15.yml) | 通过 | V15 · Linux 入口交接模拟 |
| 12-19 22:07 | [50496864242](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50496864242) | [`59e2ba79`](https://github.com/1126188417/caihong-macos-8gb/blob/59e2ba79a1ccfad91fcc14367e85032b6d51ef39/.github/workflows/caihong-v16.yml) | 通过 | V16 · 4 MiB 复制及损坏反例模拟 |
| 12-19 23:22 | [50504411623](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50504411623) | [`2daf727b`](https://github.com/1126188417/caihong-macos-8gb/blob/2daf727bd0ef72bf5be4c923b9f0c426362ba3dc/.github/workflows/caihong-v18.yml) | 通过 | V18 · SEC 入口片段模拟 |
| 12-19 23:56 | [50507822270](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50507822270) | [`17c23687`](https://github.com/1126188417/caihong-macos-8gb/blob/17c23687b080c94ec8cdd65ab9a93fa532a1478e/.github/workflows/caihong-v21.yml) | 通过 | V21 · 独立诊断 C 函数和栈模拟 |
| 12-20 00:44 | [50512797900](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50512797900) | [`b87089c9`](https://github.com/1126188417/caihong-macos-8gb/blob/b87089c9f164185d9d565348bfab290a864757c8/.github/workflows/caihong-xnu-compile.yml) | **停止** | XNU · 编译归档缺 OS/trusted-key.bin |
| 12-20 01:07 | [50515207815](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50515207815) | [`97105bf4`](https://github.com/1126188417/caihong-macos-8gb/blob/97105bf4f04143e7be6ea543252b732af552099e/.github/workflows/caihong-xnu-headers.yml) | **停止** | XNU · 签名头通过，后续构建出现符号链接错误 |
| 12-20 01:17 | [50516255049](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50516255049) | [`2d425e34`](https://github.com/1126188417/caihong-macos-8gb/blob/2d425e3440239ee36d9f010051a2bc868af9d2d3/.github/workflows/caihong-xnu-headers.yml) | 通过 | XNU · 原生链接通过，尚未预链接 |
| 12-20 01:28 | [50517423470](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50517423470) | [`66ea5a05`](https://github.com/1126188417/caihong-macos-8gb/blob/66ea5a05a7033fbeeace14395423cc6fc8f1e303/.github/workflows/caihong-kernel-input.yml) | 通过 | KernelCache · 124,518,400 字节 ARM64 输入检查 |
| 12-20 08:40 | [50560636865](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50560636865) | [`deb315a8`](https://github.com/1126188417/caihong-macos-8gb/blob/deb315a886444731347fec4bd2b2be0afdb0a3ab/.github/workflows/caihong-xnu-prelink.yml) | **停止** | 预链接 · 报告不满足当轮严格验收条件 |
| 12-20 08:52 | [50561694594](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50561694594) | [`0b89f243`](https://github.com/1126188417/caihong-macos-8gb/blob/0b89f2434c6adb5423275c4b011af80811d3808c/.github/workflows/caihong-xnu-prelink.yml) | 通过 | 严格预链接 · 所选闭包未解析引用与占位函数均为 0 |
| 12-20 10:02 | [50568092263](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50568092263) | [`f188e222`](https://github.com/1126188417/caihong-macos-8gb/blob/f188e222afab2a8a7b0b2f7056eb046d151d3711/.github/workflows/caihong-loader-fit.yml) | 通过 | 加载器 · 主机解析真实预链接候选，合成 ADT |
| 12-20 10:21 | [50569864138](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50569864138) | [`b54b2093`](https://github.com/1126188417/caihong-macos-8gb/blob/b54b209325667870e29e526f619320634c5a3bc7/.github/workflows/caihong-8gb-bounded.yml) | 通过 | UEFI · RELEASE 有界分配与固件卷检查 |
| 12-20 11:51 | [50577727179](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50577727179) | [`3c1ddf47`](https://github.com/1126188417/caihong-macos-8gb/blob/3c1ddf4772708a704b14665aab2a5d68e9d38385/.github/workflows/caihong-8gb-handoff.yml) | 通过 | H1 · 同一作业重建和主机交接模拟 |
| 12-20 14:16 | [50590228293](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50590228293) | [`e9d69909`](https://github.com/1126188417/caihong-macos-8gb/blob/e9d69909aca0372683cb145b059106dbdbda73d5/.github/workflows/caihong-8gb-h3.yml) | 通过 | H3 · 真实候选主机 FAT 往返及 256 块比对 |
| 12-20 14:37 | [50592067235](https://github.com/1126188417/caihong-macos-8gb/actions/runs/50592067235) | [`747eb242`](https://github.com/1126188417/caihong-macos-8gb/blob/747eb242309a0779edeef9b9001654d445e8fb46/.github/workflows/caihong-8gb-h4.yml) | 通过 | H4 · DEBUG 固件与关键驱动顺序 |

## 固定版本

| 输入 | 本次使用的版本 |
| --- | --- |
| 板级源码 | [breezeczz/UniXNU-caihong · d6e55af](https://github.com/breezeczz/UniXNU-caihong/tree/d6e55af82d1837190fa1b8ce22e22ba328f6c66d) |
| 主工具链 | [UniXNU · 429d337](https://github.com/UniXNU/UniXNU/tree/429d337ca53c8f88759710c4daf35bd6ff502f5f) |
| 共享 SoC 层 | [UniXNU-sm8550-common · 23b2049](https://github.com/UniXNU/UniXNU-sm8550-common/tree/23b2049fcd9e30356161def84231334fb55ecca9) |
| 加载器 | [DarwinBoot · 5243c68](https://github.com/UniXNU/DarwinBoot/tree/5243c68ec332a227fe3680cd5da6d5a0e127035c) 加工作流列出的补丁 |
| 内核 | macOS 27.3 `26C5035r` · XNU `ac9718fb1af618d5ce8678d0dc6e8a58f252216f` · 16 KiB 目标页 |
| 工具环境 | XNU 作业使用 macOS 26 运行器。早期编译记录为 Xcode 26.6 / 17F113。UEFI 使用 Ubuntu 24.04 和 EDK II / CLANGPDB。依赖、补丁和校验值以各次工作流为准。 |
| 比较对象 | [d573282 · 26C62](https://github.com/breezeczz/UniXNU-caihong/tree/d573282f5314186a851854a41bdc681a821837d5)，仅做对照，未替换基线。 |

### 如何理解通过和停止

- 首次 EDK II 失败定位到 `MdePkg.dec` 的 MIPI Sys-T 包含目录。V4.1 验证了 MIPI Sys-T、libspdm、libfdt 和 Brotli。V5 的 FD 与 V4.1 相同，4,194,304 字节，SHA-256 `fbd74b470a7696da20b96ed664f186944188377c63355f10156d5452017e5a73`。内层 48 个文件，15 个 SEC 描述符，3 个模块匹配。未发现已知 UFSDxe 并不能排除所有存储访问。
- XNU 的早期失败分布在策略输入、链接、预链接回执三个阶段。找到日志中的单行链接错误时，先核对最终阶段和退出状态。后续成功记录只验证了 CI 用的三个公开签名头，完整系统卷数据块没有验收。
- 严格预链接的 0 未解析引用、0 占位函数仅覆盖所选组件闭包。`loadable=false`、`runtime_qualified=false` 是报告字段。没有对应的平板运行结论。各次内核同为 142,770,176 字节，SHA-256 不同，不能以长度认定同一产物。
- RELEASE 有界分配工作流输出 4 MiB 固件，DarwinBoot 为 27,648 字节，SHA-256 `4a94226e26955801a40e2a18ad0b3c0cf28fe6f2011e8e816faf030ad50f6ab6`。H4 对固定版本的该工作流验摘要后转换为 DEBUG 构建，加入优先表检查。两份 FD 摘要及模块信息见 JSON，不能混用。
- 早期 [窗口检查](../tests/check_window.py) 和 [碎片实验](../tests/check_fragmentation.py) 依赖外部源码。后期 [有界分配测试](../.github/workflows/caihong-8gb-bounded.yml) 使用两组负载和模拟 EFI 服务，16,044 个合成场景含两次预期拒绝，均在附加负载组。样本没有统计意义上的真机成功率。
- [H1](../.github/workflows/caihong-8gb-handoff.yml) 的主机回执为 `seg=10 head=260259840 stress=478363648 ram=6264193024 fit=10 reject=5 late=2`。加载器在高地址跨度内从 6 GiB 到 4 GiB 以 512 MiB 递减，验证连续空间、排除表和窗口外内存，成功后回填窗口。早期 V3 的固定 4 GiB 窗口与此处的合成输入用途不同。
- [H3](../.github/workflows/caihong-8gb-h3.yml) 先用主机工具从 FAT 读回内核、ADT 和配置，再逐块解压与卷内容比对。[H4](../.github/workflows/caihong-8gb-h4.yml) 核对固件内的模块和优先顺序，未调度执行这些驱动。两者没有联合启动。

### 工作流维护

归档时 H3、H4 仅手动触发。H1 和有界分配工作流也监听 main 上各自 YAML 的改动。文档和离线快照更新不需要运行上述作业。旧脚本 [hermes_report.py](../tools/hermes_report.py) 只读取 H1 元数据。不要把旧作业绿勾当作当前设备验收。

[回到首页](../README.md) · [接手指引](../RESUME.md)
