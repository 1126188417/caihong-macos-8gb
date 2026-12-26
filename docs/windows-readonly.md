# Caihong OPD2404 · Windows 只读检查工具

这是供复核后的下一阶段使用的工具，不是本轮设备操作指令。**先不接设备，只做自测。** 没有镜像、驱动或 fastboot 程序。不要执行来自非可信来源的同名程序。PowerShell 若阻止脚本，不要绕过策略；停下核查来源和本机策略。

第十一轮脚本只接受同一行的查询字段值；空值跨行、空字段与有效字段并存、两份冲突字段都必须停止。脚本 SHA-256：`63d2fdc948c772f314eb1e7d58094f504e9ed0003331c41407a26b5fcb1770f0`。这是预检，不是固件日志采集器；断开/重新枚举不是阶段回执。

## 无设备步骤

- 先把 Arch 的 `caihong-r10-private` 目录或它的本地打包副本、`caihong-r11-private.zip` 增量、旧的 18 分区备份 ZIP 和另外备份的个人数据，分别存到本人控制的加密介质。不要发给 AI、公开仓库或网盘。三份包互不替代，R11 增量没有重复打入 R10 或 18 分区备份。比对各份文件在源端保存的 SHA-256。分别解开 R10、R11 后，用内附 `Verify-Copy.ps1 -Folder <清单所在目录>` 核实每个文件。校验不等于恢复演练。
- 解压本工具，在当前目录打开 PowerShell。先对照 GitHub 提交和报告校验脚本摘要，再运行 `./Caihong-ReadOnly.ps1 -SelfTest`。只用合成数据，不找设备。不要把私人目录放到同步盘。
- 准备 [Google 官方 Platform-Tools](https://developer.android.com/tools/releases/platform-tools)、可信设备驱动、可靠数据线和直连 USB 口。确保不依赖平板文件系统即可取得恢复资料。Windows 主机的时钟和时区需准确。

## 仅在独立复核后、设备已经由机主置于 bootloader fastboot 时

将已校验的公开 Arch 参考文件单独命名为 `arch-release.img`，和可信 Platform-Tools 目录放在此目录。**该文件只用于读取大小和 SHA-256，绝不发送给设备。** 示例仅作未来只读预检：

```powershell
./Caihong-ReadOnly.ps1 -Fastboot .\platform-tools\fastboot.exe -File .\arch-release.img -ExpectedSHA256 11a3256ac5846bc0c8cbf7be4c49b7e49dd31805f90ac655d8a8550b052c8aa8 -ObserveSeconds 30
```

只允许 `devices` 和指定设备的 5 个 `getvar`。期望唯一设备、`product=pineapple`、`current-slot=b`、`is-userspace=no`、`unlocked=yes`、可解析的下载上限不小于参考文件。缺字段、冲突、超时、工具返回异常、掉线未恢复或更换设备均停止。新实验文件要用其自身已审核的摘要和大小，不得借用参考值。

输出位于 `%LOCALAPPDATA%\CaihongPrivate\<本次随机目录>\private.jsonl`，有 UTC、退出码、stdout 和 stderr，包含设备标识，**不得原样分享**。同号重新出现会再核实全部字段；不要求在窗口内制造断连。秒级采样可能漏掉极短断连。仅记录脚本自己的查询，不能旁听其他进程的传输、不能区分线缆故障与设备复位。没有真实早期固件日志接收器。即使通过，也只证明本次只读预检，不允许启动或刷写。
