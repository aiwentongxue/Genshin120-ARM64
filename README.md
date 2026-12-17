# Genshin120-ARM64

**简体中文** · [English](README_EN.md) · [测试报告](VERIFICATION.md) · [国际服测试说明](国际服测试说明.txt)

在 Apple 芯片 Mac 上，用同一个 Windows ARM64 程序启动原神 PC 国服或国际服，将运行时帧率上限设为 **120 FPS**。适用于 CrossOver Preview 的 ARM64 Wine 容器，游戏本身仍由 CrossArch 运行。

**[下载双服候选版 v1.2.0-rc.1（Windows ARM64 ZIP）](https://github.com/aiwentongxue/Genshin120-ARM64/releases/download/v1.2.0-rc.1/Genshin120-ARM64-v1.2.0-rc.1.zip)** · [发布说明与校验文件](https://github.com/aiwentongxue/Genshin120-ARM64/releases/tag/v1.2.0-rc.1) · [国服稳定版 v1.1.0](https://github.com/aiwentongxue/Genshin120-ARM64/releases/tag/v1.1.0)

国服 7.3.0 已在真实游戏中验证。国际服已通过模拟客户端测试，实际启动、帧率和稳定性仍待国际服玩家验证。国际服可先用 `--global --inspect` 检查安装文件。

**国服实测**　将 MacBook Pro 的 120 Hz 内建屏设为主屏，再把游戏移到内建屏全屏运行，大世界两分钟平均 56.94 FPS。保持画质和垂直同步不变，同一进程转向天空后一分钟平均 92.84 FPS，最高一秒约 110 FPS。候选版两轮国服测试共 80 次定期回读，上限均为 120。详见[多屏对照与实测条件](VERIFICATION.md)。

## 快速开始

1. 在 CrossOver Preview 中确认目标容器类型为 ARM64，转译引擎为 CrossArch。先用官方启动器完成游戏更新并确认可以进入游戏。
2. 退出游戏和其他帧率工具。将成品 ZIP 解压到游戏目录之外，保留旧版以便回退。
3. 选择安装游戏的容器，点击「运行命令」，选中 **原神120帧解锁器-ARM64.exe**。首次运行可以留空参数。
4. 只有一个有效客户端时直接启动。同时找到两服时，每次显示选服窗口。需要手选时，在实际安装目录中选择下表的 EXE，避开启动器和 macOS 替身。

| 客户端 | 游戏主程序 | 固定启动参数 |
| --- | --- | --- |
| 国服 | `YuanShen.exe` | `--cn` |
| 国际服 | `GenshinImpact.exe` | `--global` |

两服装在同一容器时，可以将同一 EXE 分别加上两个参数，各自保存为一个启动器，例如「原神国服 120」和「Genshin Impact 120」。指定服务器后只接受对应客户端。两服装在不同容器时，在各自的容器里运行即可。

程序在后台跟随自己启动的游戏。退出游戏后程序自动结束。下一次通过官方启动器正常进入游戏，即可恢复原来的帧率限制。

## 安装检查和选服

| 运行参数 | 行为 |
| --- | --- |
| 留空 | 检查当前容器内的安装记录，按有效客户端数量决定启动或选服 |
| `--cn` 或 `--global` | 只检查、选择和启动指定版本 |
| `--pick` | 跳过安装记录，手选游戏并启动 |
| `--inspect` | 手选文件并显示检查结果，不启动游戏 |
| `--verify-client` | 静默检查安装记录，查看 `check.log`，不启动游戏 |

可以组合一个服务器参数和一种运行方式。例如用 **`--global --inspect`** 检查国际服文件，用 **`--cn --verify-client`** 静默检查国服。两种检查模式都不会设置帧率。静默检查只要指定范围内至少有一个客户端通过即返回 0，详见日志中的 CN 和 Global 结果。

程序会检查米哈游启动器和 HoYoPlay 的本地安装记录，跳过失效的旧路径。同一客户端的多条记录会合并。同一服有多个不同的有效安装时会要求手选。手选结果不写回注册表。

## 帧率与兼容性

- 上限固定为 120 FPS，无需配置文件或热键。游戏在切换场景时重设上限，程序会重新核对。
- 只调整本次启动的客户端的运行时帧率上限。保留垂直同步、画质、分辨率、优先级、Wine 环境和游戏安装文件。
- 依据游戏资源、安装清单和主程序结构检查兼容性，不依赖游戏版本号。清单摘要用于检查本地文件一致性。客户端格式改变后可能需要更新本工具。
- 不接管已运行的游戏。同一容器一次只启动一个客户端。检查失败或系统拒绝访问时停止操作，不绕过反作弊组件。
- 程序为非官方工具，界面为简体中文，EXE 未签名。运行时修改可能带来账号风险，请自行评估。

## 排查问题

| 现象 | 建议 |
| --- | --- |
| 找不到客户端 | 确认容器和盘符映射，用 `--inspect` 检查实际游戏文件，再用 `--pick` 启动。 |
| 找到另一服，想启动的版本未出现 | 用对应的 `--cn` 或 `--global` 参数单独检查。 |
| 安装清单、资源或游戏标识不一致 | 等待更新完成，使用对应的官方启动器检查游戏完整性。请保留原始文件。 |
| 无法唯一确认帧率位置 | 暂时从官方启动器运行，等待兼容性更新。 |
| 游戏已在运行 | 正常退出游戏和旧版帧率工具后再试。 |
| 菜单仍显示 60 | 查看 `latest.log` 中的 Selected、`Active: cap=120` 和 `Sample cap=120`。实际显示帧率还受屏幕、同步和负载影响。 |
| 选了高刷新率主屏，实际帧率仍接近 60 | 先确认游戏窗口所在的屏幕。实测中即使内建屏是主屏，游戏也可能在 60 Hz 外接屏上启动。把窗口移至目标屏幕并恢复全屏，再比较相同场景。 |

日志位于 **%LOCALAPPDATA%\Genshin120-ARM64**。正常启动写入 `latest.log`，检查模式写入 `check.log`。该目录不可写时会尝试临时目录。下一次同类运行会刷新日志。

## 从源码构建和验证

在 Apple 芯片 Mac 上安装 Python 3.9 或更新版本及 Apple 命令行开发工具。在源码根目录执行以下命令。

~~~bash
bash scripts/build.sh
bash tests/compatibility.sh
python3 tests/fixture_files.py
python3 tests/test_measurements.py
python3 tests/run_isolated.py 'build/原神120帧解锁器-ARM64.exe'
python3 scripts/package.py
~~~

脚本下载并核验 [LLVM-MinGW 20261202](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261202)。构建和模拟测试不需要游戏文件。隔离测试需要安装 CrossOver Preview，可追加国服或国际服游戏主程序的 macOS 路径，检查临时副本。启动测试仅运行模拟程序。

EXE 位于 build，成品、源代码和校验文件位于 dist。使用 `--out` 可选择新的打包目录。实测工具见[本地采样说明](docs/measurements.md)，历史数据见[国服 v1.1.0 报告](docs/v1.1.0.md)。

## 来源与许可

基于 [xiaonian233/genshin-fps-unlock 的 dbdd2a1 提交](https://github.com/xiaonian233/genshin-fps-unlock/tree/dbdd2a1959dd2f940b39328256990a23e9af890e) 适配，参考 [BaiCaiYu1123 提交的 PR #61](https://github.com/xiaonian233/genshin-fps-unlock/pull/61)。感谢 Genshin120-Global-ARM64 1.1.0-g1 改版贡献者提供国际服安装记录、资源识别和测试用例。

采用 [MIT 许可证](LICENSE)，保留 RiceCake 的原始版权声明。
