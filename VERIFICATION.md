# Genshin120-ARM64 v1.2.0-rc.1 实测报告

## 验收结论

| 验证项 | 国服 Windows x64 | 国际服 Windows x64 |
| --- | --- | --- |
| 本机安装识别 | 7.3.0 实际安装通过，自动启动进入大世界 | 本机未安装，单独检查返回 11，未误启国服 |
| 运行时上限 | 已回读 120 FPS，进入大世界时恢复成功 | 模拟客户端通过，真实游戏待测 |
| 实际显示超过 60 FPS | 本轮四段统计均未观测到 | 待测 |
| 实际显示达到约 120 FPS | 本轮四段统计均未观测到 | 待测 |

国际服改版作者反馈旧的国际服单服版本能启动。双服候选版的真实国际服结果须单独验证，见[国际服测试说明](国际服测试说明.txt)。

## 国服实测

- 2026 年 12 月 17 日，Apple M2 Max，macOS 27.4，CrossOver Preview 20261211 / 27.0.0.41428。
- ARM64 Wine、CrossArch、D3DMetal 和 MSync。外接 5120 × 2880、60 Hz 显示器始终为主屏。MacBook Pro 内建屏的当前显示模式为 3456 × 2234、120 Hz。系统显示器排列和刷新率未变。
- 在原有容器中无参数运行，程序识别并启动国服。游戏运行约 26 分 25 秒，52 次定期回读均为 120，累计设置 3 次。首次进入大世界期间，游戏将上限重置为 60，解锁器再次将其恢复到 120 并读回确认。传送完成后前 3 次回读也均为 120，累计写入次数保持为 3。
- 同一个国服进程先在外接主屏运行，再由测试者移到内建屏，依次测试窗口与全屏模式。内建屏全屏切换后的前 5 次回读均为 120，没有新增设置操作。
- 保持原有垂直同步、游戏画质和容器选项。Screenmanager 记录从原先的 3456 × 2234 全屏变为主屏的 5120 × 2880 全屏，手选窗口模式后变为 3200 × 1800，最后回到 3456 × 2234 全屏。恢复全屏和退出游戏后分别核对了 17 项配置和文件摘要，两次均与启动前全部一致。解锁器不指定分辨率，不写入注册表。
- 游戏正常退出，返回码为 0。解锁器记录退出事件后自动结束，复查未发现本次启动的游戏和解锁器进程。

| 观测区间 | 有效窗口 | 显示间隔数 | 加权平均 | 窗口中位数 | 窗口均值范围 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 外接主屏 · 大世界加载后第 10 至 130 秒 | 120 | 7,142 | 59.52 FPS | 60.00 FPS | 41.00 至 60.00 FPS |
| 外接主屏 · 传送加载后第 10 至 70 秒 | 60 | 3,584 | 59.73 FPS | 60.00 FPS | 54.00 至 60.00 FPS |
| 内建屏 · 窗口模式切换后第 10 至 130 秒 | 120 | 7,141 | 59.51 FPS | 60.00 FPS | 52.00 至 60.00 FPS |
| 内建屏 · 全屏切换后第 10 至 130 秒 | 119 | 7,076 | 59.46 FPS | 60.00 FPS | 53.45 至 60.00 FPS |

![国服大世界实际显示帧率](docs/rc1-cn-world.png)

![国服传送后的实际显示帧率](docs/rc1-cn-teleport.png)

![窗口模式实际显示帧率](docs/rc1-cn-window.png)

![内建屏全屏实际显示帧率](docs/rc1-cn-builtin.png)

使用 metalperftrace 观测实际游戏进程的 WineMetalLayer，排除启动、登录以及加载或窗口切换后的前 10 秒。每个点表示一个有效统计窗口。用显示间隔总数除以累计间隔时长计算加权平均，不填补缺失窗口。图中虚线为 120 FPS 上限。

显示间隔无法单独证明引擎在屏幕之外完成的渲染帧数。内建屏全屏的两分钟区间有约 119 秒有效显示间隔。四段统计均未观测到实际显示突破 60 FPS，也未观测到约 120 FPS。此次从外接主屏启动后移动游戏，未将内建屏设为主屏进行冷启动对照。现有记录不能确定造成显示限制的具体原因。本次没有原版对照，不能据此推算性能提升。此前不同显示条件下的[国服 v1.1.0 测量](https://github.com/aiwentongxue/Genshin120-ARM64/blob/v1.1.0/VERIFICATION.md)单独保留。

CrossOver 在测试期间反复输出 MSync 资源池耗尽警告。采样和上限回读仍在继续，未调整 MSync，也未将帧率表现归因于该警告。

## 自动化验证

| 测试 | 结果 | 验证范围 |
| --- | ---: | --- |
| 本机兼容性 | 59 项通过 | 兼容布局、文件边界、双服标识、清单、参数互斥与固定上限，启用 ASan 和 UBSan |
| 离线文件 | 22 项通过 | 两套合成安装、中文路径、错误资源、重复记录、文件大小与摘要不一致 |
| CrossOver 隔离 | 81 项通过 | 临时 ARM64 容器、Windows x64 模拟客户端、双服发现、选服按钮、取消、快捷方式、异常退出与清理 |
| 采样及配置工具 | 11 项通过 | 渲染进程与客户端匹配、区分两服配置、缺失值处理、统计区间和旧数据兼容 |

隔离测试通过正式候选 EXE 验证自动启动、两种快捷方式和静默检查。交互测试用独立测试程序加载同一窗口资源，在自己的窗口中驱动按钮，模拟手选文件和提示框响应。测试不会自动操作真实游戏。模拟客户端在多次场景重设后均能恢复 120，相邻测试数据和进程优先级保持不变。

## 构建与校验

LLVM-MinGW 20261202 UCRT · Clang 23.1.7 · Windows ARM64 PE32+ GUI · 未签名。启用 ASLR 和 NX，仅依赖 Windows 系统组件。已将源码包独立解压重建，EXE 与实测文件逐字节一致。EXE 的 SHA-256 如下。

~~~text
32309f6c701cb6c4248c80c3a8b83273ff5bcc42b2db22a0010195962fa95e8d  原神120帧解锁器-ARM64.exe
~~~

## English summary

The mainland China 7.3.0 client launched automatically. Its first 40 periodic checks over about 20 minutes all returned 120. The launcher restored the cap when entering the open world. It remained at 120 after teleportation and after changing displays.

The 5120 × 2880 external display remained the 60 Hz primary throughout. The open-world and post-teleport intervals averaged 59.52 and 59.73 displayed FPS. On the built-in 120 Hz panel, the 3200 × 1800 window averaged 59.51 FPS and full screen at 3456 × 2234 averaged 59.46 FPS across 119 valid windows. None of the four measured intervals showed sustained output above 60 FPS. These measurements establish display cadence only. The game was moved after launch. No separate cold start with the internal panel as primary was performed.

Saved display dimensions and window mode followed the manual changes. All 17 digests matched the pre-launch values both in 3456 × 2234 full screen and after exit. The game exited with code 0 and the launcher closed automatically. Neither process remained. CrossOver logged MSync pool warnings. Their effect on performance was not isolated.

The Global edition passed synthetic tests, including both HoYoPlay registry keys, the selection dialog and the two shortcuts. Gameplay, the cap, displayed FPS and stability on an actual Global game remain unverified. See the [Global testing guide](国际服测试说明.txt). The unsigned Windows ARM64 executable was reproduced byte for byte from the source archive. Game updates can change compatibility.
