# 8 GB 合并测试

[打开 Actions](https://github.com/1126188417/caihong-macos-8gb/actions/workflows/caihong-batch.yml) → **Run workflow** → 选择 `main` → **Run workflow**。运行开始后可以关闭网页，平板可休眠。结束后先看 Summary，追查细节时下载 `caihong-offline-report` 中的 `batch-report.json`，留存 14 天。不要把私人镜像或备份作为输入。

## 第十八轮 · 探针对照

[第十八轮报告](round18-results.md) 对应 low intervals、probe contrast 和 UEFI trial review。复用 Linux 批次，未重编 XNU。通过只表示测试与预期一致。

## 第十七轮 · 段表和输入使用时段

[第十七轮报告](round17-results.md) 复用下方 macOS 工作流，名称已更新为 R17。Linux 新增 input lifetime，核对加载顺序及 LocateInputs。历史 R16 输出标签仍用于驱动回读步骤。

## 第十六轮 · XNU 驱动回读

[第十六轮报告](round16-results.md) 区分两项作业。普通 Linux 批次含 R16 reader control 和 USB snapshot，不编译 XNU。需要重新构建并验证真实卷时，选择[独立 macOS 工作流](https://github.com/1126188417/caihong-macos-8gb/actions/workflows/caihong-r16.yml)，核对 xnu 步骤和 R16 PASS 输出。报告作业单独成功不能代表 xnu 成功。两者均不导出镜像。

## 第十五轮 · 压缩块读取

[第十五轮报告](round15-results.md) 对应 packed reader、H3 rebuild inputs、packed lifetimes 和 early log inputs。合成卷只在运行器临时目录和主机内存中使用。未构建 XNU。

## 第十四轮 · 实际 FD 字节与容量

[第十四轮报告](round14-results.md) 对应 FD bridge、exit records、H3 capacity 和 trial decision。最后一项检测预期的 NO-GO，绿色状态不授权试启。只有 JSON 报告上传。

## 第十三轮 · 输入与返回

[第十三轮报告](round13-results.md) 对应 entry sources、return marker 和 copy fixtures 三项。前两项用历史树副本，最后一项只用临时合成 ZIP。真实副本只在机主本地检查。

## 第十二轮 · 复制前检查

[第十二轮报告](round12-results.md)。在 63 项之上增加 shim guard，复用 Unicorn、固定历史 DTB 和原始 BootShim。新汇编只作为独立模拟输入，不参与固件编译或打包。检查结果在 results 下的 shim guard 行。

## 第十一轮 · 地址存活期和 initrd 消费者

[第十一轮报告](round11-results.md)。保留第十轮 61 项，增加 `v2 lifetimes`（锁定 Shim 指令及窗口/边界模型）、`initrd consumers`（两个驱动入口、真实 libfdt 与模拟协议）。主机请求和设备观察严格分开，CI 不下载个人资料。`stage records` 扩展到目标阶段和全部单字节翻转、截断边界，`Windows parser` 拒绝空字段跨行。

仅对已核验的历史公共 ZIP，在可信仓库根目录可执行 `python3 -B tools/batch/ram_review.py <旧ZIP路径>` 复算历史布局，包含文件偏移、FAT 空闲簇和两种写序的区别。该工具使用同目录 `lifetimes.py`，不要单独下载一个脚本或以 `-O` 关闭断言。模拟器不启动设备。历史包不等于试启许可。

## 第十轮 · 离线诊断和只读预检

[本轮报告](round10-results.md)。保留第九轮 55 项，新增 `Mu FV original`、`Mu FV candidate`、`Mu routes vs FV`、`stage records`、`RAM review`、`Windows parser`。两个变体用独立目录，复用相同十个 FV；`results.<配置>.details.audit.mu_routes` 只记录摘要、长度、场景与未启动标志。路径修复只在主机临时副本，不进入真实固件。`RAM review` 通过表示正确识别旧头部的地址冲突，不是可启动结论。Windows 检查仅执行 `-SelfTest`，不调用设备工具。阶段包没有物理接收后端。

本机日志和备份不属于 CI，禁止上传。普通复核不重跑构建。先核对已有运行和下载档案。当前停在[Windows 只读预检说明](windows-readonly.md)之前，等待独立复核。

## 第九轮 · 从查找应用到模拟 LoadImage

[第八、九轮合并报告](round9-results.md)。`boot route host` 与其他主机检查并行，提取锁定版本的注册、变量解码、BDS 筛选与加载请求片段。先用无代码 PE 头夹具做接口检查。`FV to LoadImage` 复用原十组编译，使用每个内层 FV 的 UniXNU 应用 PE，逐字节比对模拟请求中的缓冲区。每组检查 13 个场景，记录在 `results.<配置>.details.audit.route`；不要把这些场景当作额外的固件组或 Actions 项。

`route.error` 表示进程、超时或回读失败；前置失败下游标 SKIP。模拟环境不调用真实变量服务，不加载或执行镜像。实际应用字节只在临时工作区和进程间传递，上传清单仍仅为脱敏 JSON。

## 第八轮 · 菜单出现之前

[第八轮报告](round8-results.md)保留原 47 项，并入 `boot registration`（原注册入口和模拟变量）、`vendor synthetic`（临时合成 ZIP，无真实备份）、`BDS host`（实际序列化、等待及筛选函数）、`boot sources`（固定源码、依赖表达式反例）、`pre-menu signals`（计数器与串口路径）和 `boot FV dependencies`（10 个内层卷）。前五项与其他独立主机检查分组并发，固件仍按原序分别构建。只需查看同一份 JSON 中各配置的 `details.audit.boot`、`serial_refs`、`usb`，不上传 FD。

`BDS host` 使用内存中的假设备路径和启动返回值，不执行应用。负对照要求热键分支的未启动等待触发特定退出码 87，不接受超时。`menu-poll` 仍只覆盖应用菜单内的单次等待，不会改变更早的 BDS 行为。

## 事件不再送达

[第七轮](round7-results.md)增加 silent timer、reset evidence、handoff limits、menu-poll、boot components 五项。旧的 USB inventory 与 protocol inventory 分别保留前八组、前九组范围。当轮主机启动项和合成 vendor 测试单独运行，未计入当轮 Actions 总数。

## 菜单定时器与黑屏证据

[第六轮](round6-results.md)保留第五轮检查，新增 `timer faults`、`USB dependencies`、`frame bounds`、`menu-guard`、`protocol inventory`。原 `USB inventory` 仍只看前八组。不要把原模拟器主动返回的等待错误当作修复证明；严格负对照必须在未启动的定时器进入等待时以 86 退出，候选不得走到这里。

同一任务中，分目录的 ARM64 模拟和互不写入对方源文件的主机检查分批并发，最多三个工作线程；日志各自收集，汇总串行写入。固件使用独立输出目录，逐个编译并恢复临时源码。配置或依赖失败时先看出错行，再看 `SKIP` 链；不要删除断言或重复启动已在运行的任务。

## 菜单首帧与 USB 检查

[第五轮](menu-marker.md)在 33 项基础上加入图形协议注册、菜单模拟、第八组固件与 USB 依赖检查。共 37 项，包含环境准备和编译步骤。

## 菜单前显示检查

[第四轮](early-gop.md)增加历史 DTB、图形协议模拟、菜单路径和第七组编译。仅在 early-gop 临时变体修改 SimpleFb，原来六个对照保持不变。报告中的历史 DTB 字段是观测值，0 代表对应文本未命中。

## 上游比较与生成的设备树

[联合验证](combined-8gb.md)在原有 23 项上增加两项固定输入准备、上游差异、直连存储拒绝、双帧检查和实际生成的 ADT 与主机加载器联测。UFS rejection 通过表示测试正确识别了不兼容。六份 UEFI 继续沿用原固定版本。

## 启动进度与显示检查

新增三项分别检查归档与 8 GB 覆盖表、主机模拟回调、旧菜单的默认重启路径。每组固件另核对 50 项 DDR 范围和 DXE APRIORI 清单，原有 14 项关键描述符仍检查。详见[结果与证据边界](dxe.md)。

## 首次完整结果 · 北京时间 2026-12-25

[运行 51626834558](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51626834558) 对应 [7f656c7](https://github.com/1126188417/caihong-macos-8gb/commit/7f656c7b0f4f17b63ddf1669a2e074be4fad0394)，用时 3 分 41 秒。共 20 行通过，包含准备步骤，0 失败，0 跳过。两项基线的 SHA-256 前缀与历史记录一致。唯一上传的产物为报告压缩包，2,326 字节。以下是从任务日志保留的摘要，固件哈希只显示前 12 个十六进制字符。

<details>
<summary>查看 20 项结果</summary>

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
interactive PASS 4 MiB / 14 SEC / f49282be85cd
reset PASS 4 MiB / 14 SEC / f02cf5d3ada5
watch PASS 4 MiB / 14 SEC / d6d857326780
display PASS 4 MiB / 14 SEC / cbd0116ae354
keep PASS 4 MiB / 14 SEC / 93480528c60a
alpha PASS 4 MiB / 14 SEC / e1aa0b3065bf
```

</details>

[此前一轮](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51626395670)的校验基准由本地多一个尾部换行的副本生成，导致探针校验失败、五组跳过。已依据上游 Git 对象 `c88c04206cd4624ffb0ae87e5538c4ada5aa9643` 更正摘要，仍逐字节校验。原版 reset 与四组临时修改的探针分开处理。

## 一次能回答哪些问题

- 在同一 Ubuntu 24.04 任务中共用 LLVM、Unicorn、固定源码和 BaseTools。V14、V15、V16、V18、V21 分目录重跑合成 ARM64 入口、复制、返回和栈检查。模拟使用各自的历史样本，没有运行新固件。
- 运行 [H6 归档复核](../tests/check_archive.py)，交叉核对显示、内存和存储算术。
- 对 8 GB Stage 1 的加载器复查 16,044 个合成内存案例与反例。这里排除 PadRam06、07、12，和早期 H6 的统计口径分开。
- 每组固件单独编译，在编译期检查实际宏定义。核对 4 MiB FD、SEC 内的 14 项描述符、关键 ARM64 模块、已知 UFSDxe GUID 缺席、复位模块是否按预期出现、BootShim 和不同配置的重复哈希。相同哈希会触发复核，哈希不同也不能证明功能生效。
- 只上传 JSON。不会打包 Android 启动镜像、触碰设备、构建 XNU 或准备系统卷。这里的离线指不连接平板，GitHub 运行机需要联网取得编译依赖。

## 如何读结果

| 配置 | 变化与对照基准 | 失败时优先看 |
| --- | --- | --- |
| interactive | 交互基线，无复位模块 | 公共工具、板级覆盖、加载器与内存描述符 |
| reset | 加入原复位模块 | 模块和固件卷收录条件 |
| watch | 同时启用硬件看门狗与交接协议，使用临时 RAM 版探针 | 协议可见范围、函数定义和依赖 |
| display | 增加显示交接 | 显示相关符号与编译条件 |
| keep | 增加固件显示保留选项 | 探针和加载器接收的宏 |
| alpha | 增加面板图样代码 | 图样代码编译与链接 |
| early-gop | 基于 reset，在 SimpleFb 注册后尝试画中央色块 | 驱动摘要和绘图条件 |
| menu-marker | 基于 early-gop，图形菜单初绘后尝试画左上角色块 | 菜单应用摘要和对照模块一致性 |
| menu-guard | 基于 menu-marker，定时器错误不再选择菜单动作 | 两处调用者、应用 PE、完整 APRIORI、三个对照 PE |
| menu-poll | 基于 menu-guard，改用有限次数的事件检查 | 每次等待预算、按键、超时退出、控制模块一致性 |

前六个是有依赖关系的对照组。watch 同时改变了协议代码和两个开关，需要结合日志判断。各组从固定源码生成，输出目录分开。**编译成功不代表看门狗运行、显示点亮或 DXE 已进入。**

- `FAIL` 看该行第一条错误，再展开对应日志组。基础项失败先解决一次。独立配置失败会继续收集其他结果。
- `SKIP` 表示前置项未通过，不能算一次新的编译错误。任何 FAIL 或 SKIP 都会让整轮返回失败。运行机未完成安装或任务被取消时，报告可能不完整。
- `PASS` 仅对应本行。只有新输入或新的可检验假设才需要重跑。下一步优先寻找能区分复位来源和显示问题的独立证据，勿用黑屏时长推断执行位置。

## 为什么保留旧工作流

[失败样本](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51622542667)暴露看门狗和显示组合缺少声明。[回退后成功](https://github.com/1126188417/caihong-macos-8gb/actions/runs/51623081461)只验证了原来的两个基线。新入口独立于老打包流程，历史记录与原文件保持不变。

- [sources.py](../tools/batch/sources.py) 固定六份工作流的文件摘要，只提取指定步骤。先核对差异，再更新摘要。禁止整段执行原打包任务。
- [profiles.py](../tools/batch/profiles.py) 集中定义开关和约束。历史错误组合及另外两个反例应被拒绝。仅在临时源码中将看门狗协议从嵌套的存储条件中分离，排除存储日志调用，保持 UFS 选项关闭。没有修改上游仓库。
- [run.py](../tools/batch/run.py) 管理前置关系、编译、审计与报告。修改实验代码先在 `ci/caihong-batch` 分支提交，将多个待验证改动集中推送一次。该分支按路径触发：合并工作流自身、`tools/batch/**`、`tests/check_registration.py`、`tests/registration_host.c`、`tests/check_vendor_display.py` 或 `tools/vendor_display.py`。主分支手动触发。
- 有 Python 3.11+、PyYAML、Bash、cpp 和固定版原始探针文件时，可从仓库根目录运行 `python3 -B tools/batch/run.py --check /path/to/PadProbeResetDxe.c`，只核对脚本与预处理条件，不编译固件。

交给下一位协作者时，提供运行链接、提交、首个失败项、其他独立失败项和一项能改变判断的后续测试。无需粘贴全部编译日志。

[首页](../README.md) · [真机记录](history.md) · [接手指引](../RESUME.md)
