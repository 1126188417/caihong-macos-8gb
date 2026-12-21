# 离线证据与复算

这份快照面向一台 OPD2404 的历史记录，不会自动适配其他设备。使用 Python 3.10+，在仓库根目录运行以下命令。

```bash
python3 -I -B tests/check_archive.py
```

输出应包含 `test_memory`、`test_display`、`test_storage` 和 `OK`。复核脚本只读取本目录内的两个 JSON，使用标准库，无需下载上游依赖。它不会查询当前硬件、生成启动文件或修改分区。

| 文件 | 来源与用途 |
| --- | --- |
| [inputs.json](inputs.json) | 以 [MemoryMapLib.c](https://github.com/breezeczz/UniXNU-caihong/blob/d6e55af82d1837190fa1b8ce22e22ba328f6c66d/firmware/Platforms/OnePlus/caihongPkg/Library/MemoryMapLib/MemoryMapLib.c) 中的 DDR 区域、机主早期 Arch 摘要及 H5 的动态 CMA 位置整理。内存为十六进制起点和字节数，分区按顺序记录首块和块数，逻辑块 4096 B。省略空 RAM 区间。 |
| [h6-results.json](h6-results.json) | H6 原始数值输出，快照 SHA-256 `0c4eae14ab6662d8686360f9b3ea4b9f5c4332be5b1047f7107ca6e112d2d07a`。不包含本机路径和私人标识。 |
| [ci.json](ci.json) | GitHub Actions 的运行编号、完整提交、尝试次数、UTC 时间、结论和阶段说明。另含四次内核摘要与两次固件结构回执，均从各自历史日志提取。 |
| [check_archive.py](../../tests/check_archive.py) | 本次归档新增的独立复核。原 H6 项目曾报告 37 项测试通过，原始测试套件未随报告提供。 |

### 复算口径

- 内存复核范围为 53 个 DDR 表项的几何关系和 PadRam 条目的覆盖情况，不含后面的 MMIO 列表。删除 06、12 重建候选。原始 Arch RAM 覆盖检查会同时标记 06 与 12。H6 JSON 只在 `fixed` 中列 06，`outside` 中列 12。脚本分别核对原始事实，再按该口径比对快照。动态重合单列，`ownership` 保留 `unknown`。
- 显示采用 H5 的两个行距和固定第二帧偏移，分别算帧间隙和总区域尾部空间。故意加入 12032 的反例。通过不代表实际屏幕已接管。
- 存储依据历史分区边界和 251,108,786,176 字节容量计算。由于目标末块越界，足以否定该机原模板及任何要求该末块的现有三段组合。此检查只用于当前快照，不能用来批准新布局。
- 输入与结果如需更新，请另存带日期的新版本，保留这份记录。CI 日志过期时可使用版本索引和摘要核对身份，无法仅靠摘要还原二进制。

[硬件档案](../hardware.md) · [返回首页](../../README.md)
