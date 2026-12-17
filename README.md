# Genshin120-ARM64

**简体中文** · [English](README_EN.md)

在 Apple 芯片 Mac 上，通过 CrossOver Preview 启动原神 PC 国服，将游戏运行时的帧率上限设为 **120 FPS**。解锁器是独立的 Windows ARM64 程序，国服 x64 客户端由 CrossArch 运行。

[下载 v1.1.0 成品 ZIP](https://github.com/aiwentongxue/Genshin120-ARM64/releases/download/v1.1.0/Genshin120-ARM64-v1.1.0.zip) · [查看 Release](https://github.com/aiwentongxue/Genshin120-ARM64/releases/latest) · [实测报告](VERIFICATION.md)

## 快速开始

1. 在装有国服客户端的 CrossOver Preview 容器里，确认能通过米哈游启动器正常进入游戏。容器类型选用 `arm64`，转译引擎使用 `CrossArch`。
2. 退出原神和其他帧率工具。将成品 ZIP 完整解压到游戏安装目录之外。
3. 在 CrossOver Preview 选中该容器，点击「运行命令」，选择 `原神120帧解锁器-ARM64.exe`，参数留空后运行。可以将该命令保存为启动器。
4. 程序会读取米哈游启动器的国服安装记录并启动游戏。如果出现文件选择框，请选择实际安装目录中的 `YuanShen.exe`，例如 `D:\Games\Genshin Impact Game\YuanShen.exe`。不要选择 macOS 替身。

解锁器在后台跟随自己启动的游戏运行。退出游戏后解锁器会一同结束。下次从米哈游启动器正常进入即可使用游戏原有的帧率限制。

## 功能和兼容性

- 固定 120 FPS 上限，无需配置文件和热键。场景切换时如果游戏重设了上限，程序会再次核对并恢复。
- 保持垂直同步、画质、分辨率、进程优先级和容器设置不变。只操作本次启动的游戏进程中的帧率数据，游戏安装文件保持原样。
- 每次启动时根据本地安装清单和客户端结构判断兼容性，不依赖游戏版本号。更新后仍能确认唯一帧率位置时，可以继续使用。清单格式或帧率实现发生变化时，可能需要更新解锁器。
- 只支持原神 PC 国服 `YuanShen.exe`。已验证的环境见下表。程序界面为简体中文，发布的 EXE 未签名。

| 验证项目 | 实测环境与结果 |
| --- | --- |
| 硬件与系统 | Apple M2 Max，macOS 27.3 |
| 运行环境 | CrossOver Preview 20261211，ARM64 Wine，CrossArch，D3DMetal |
| 游戏与输出 | 国服 7.3.0，Metal 图层 3456 × 2234 |
| 运行时上限 | 约 35 分钟内，70 次定期回读均为 120 |
| 实际显示帧率 | 首次进入大世界后跳过 10 秒，两分钟内有效窗口加权平均 95.44 FPS，部分窗口达到约 120 FPS |

![首次进入大世界后两分钟的 Metal 实际显示帧率](docs/overworld.png)

菜单仍可能显示 60。屏幕刷新率、已有的同步设置和场景负载都会影响实际帧率。[实测报告](VERIFICATION.md) 列出了场景切换后的数据、统计方法及测试限制。

## 排查问题

| 现象 | 处理方法 |
| --- | --- |
| 找不到游戏 | 确认选中了正确的容器，手动选择国服客户端文件。 |
| 安装清单缺失或不一致 | 等待更新结束，通过米哈游启动器检查游戏完整性。 |
| 无法确认帧率位置 | 程序会停止操作。先用米哈游启动器正常进入游戏，检查后续兼容性更新。 |
| 游戏已在运行 | 先正常退出游戏，再运行解锁器。它不会接管已运行的游戏。 |
| 想确认上限 | 查看 `%LOCALAPPDATA%\Genshin120-ARM64\latest.log`。`Active: cap=120` 表示成功读回上限，实际显示帧率需单独测量。 |

在「运行命令」中添加可选参数 `--verify-client` 可以只检查本地安装，结果写入同一目录的 `check.log`。正常启动时请留空。日志目录不可写时，程序尝试使用临时目录。

## 从源码构建

在 Apple 芯片 Mac 上安装 Python 3.9 或更新版本，进入仓库根目录后运行以下命令。

```bash
bash scripts/build.sh
python3 scripts/package.py
```

构建脚本自动下载并校验 [LLVM-MinGW 20261202](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261202)，无需提供游戏文件。编译产物位于 `build/`，成品包、源码包及校验文件位于 `dist/`。要保留其他构建，可以用 `--out` 指定新的输出目录。

```bash
# 使用 Apple 命令行开发工具运行兼容性测试
bash tests/compatibility.sh

# 使用 CrossOver Preview 新建临时容器，运行隔离测试
python3 tests/run_isolated.py 'build/原神120帧解锁器-ARM64.exe'
```

隔离测试可额外传入本地 `YuanShen.exe` 的 macOS 路径，以检查真实文件的临时副本。游戏副本只用于校验，运行测试使用独立的模拟程序。性能工具见[本地采样说明](docs/measurements.md)。

## 来源与许可

基于 [xiaonian233/genshin-fps-unlock 的 dbdd2a1 提交](https://github.com/xiaonian233/genshin-fps-unlock/tree/dbdd2a1959dd2f940b39328256990a23e9af890e) 适配，参考 [BaiCaiYu1123 提交的 PR #61](https://github.com/xiaonian233/genshin-fps-unlock/pull/61) 中的兼容性改动。感谢原作者和贡献者。

采用 [MIT 许可证](LICENSE)，保留 RiceCake 的原始版权声明。此项目为非官方工具。
