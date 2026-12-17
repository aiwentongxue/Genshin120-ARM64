# Genshin120-ARM64 v1.2.0-rc.1 实测报告

[在线查看完整图表 / View charts on GitHub](https://github.com/aiwentongxue/Genshin120-ARM64/blob/v1.2.0-rc.1/VERIFICATION.md)

## 验证结论

| 验证项 | 国服 Windows x64 | 国际服 Windows x64 |
| --- | --- | --- |
| 安装识别与启动 | 7.3.0 实际安装通过，自动启动进入大世界 | 模拟客户端通过。未安装实机客户端时，单独检查返回 11，未误启国服 |
| 运行时帧率上限 | 候选版两次运行共 80 次定期回读，均为 120 | 模拟客户端通过，真实游戏待测 |
| 实际显示超过 60 FPS | 已确认。内建屏天空视角连续一分钟的 60 个窗口均超过 60.5 FPS | 待测 |
| 实际显示达到约 120 FPS | 本次两轮均未测得。补测结束后的单个窗口最高为 117 FPS | 待测 |

**本报告区分游戏上限和实际显示帧率。** 上限来自解锁器的定期回读，显示帧率来自游戏进程的 Metal 显示间隔。两者可以不同。国际服需要在真实客户端上单独验证，见[国际服测试说明](国际服测试说明.txt)。

## 国服实测 A · 外接屏为主屏

- 2026 年 12 月 17 日，Apple M2 Max，macOS 27.4，CrossOver Preview 20261211 / 27.0.0.41428。
- ARM64 Wine、CrossArch、D3DMetal 和 MSync。本轮以 5120 × 2880、60 Hz 的外接显示器为主屏。MacBook Pro 内建屏的当前显示模式为 3456 × 2234、120 Hz。系统显示器排列和刷新率未变。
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

这一轮四段统计均未超过 60.5 FPS。CrossOver 在本轮反复输出 MSync 资源池耗尽警告。测试全程保留 MSync，未独立验证这些警告对帧率的影响。

## 国服实测 B · 内建屏为主屏

同一天在同一台 Mac、同一容器中，启动前先把 120 Hz 内建屏设为主屏。分别用 v1.1.0 和 v1.2.0-rc.1 重新启动游戏。macOS 与 Wine 均将内建屏识别为主屏，但两个版本进入大世界时，游戏都实际显示在 60 Hz 的 Studio Display 上。测完第一段后，将游戏移到内建屏并恢复全屏。各段都通过游戏窗口位置和 Metal 图层尺寸交叉核对。

| 版本 | 实际输出屏与场景 | 采样时长 | 有效窗口 | 加权平均 | 窗口中位数 | 窗口均值范围 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| v1.1.0 | 外接屏 · 大世界 | 120 秒 | 120 | 59.61 FPS | 60.00 FPS | 53.00 至 60.00 FPS |
| v1.2.0-rc.1 | 外接屏 · 大世界 | 120 秒 | 119 | 48.94 FPS | 45.25 FPS | 36.21 至 59.00 FPS |
| v1.1.0 | 内建屏 · 大世界 | 120 秒 | 119 | 69.40 FPS | 67.87 FPS | 52.06 至 88.00 FPS |
| v1.2.0-rc.1 | 内建屏 · 大世界 | 120 秒 | 120 | 56.94 FPS | 57.74 FPS | 47.00 至 61.74 FPS |
| v1.2.0-rc.1 | 内建屏 · 仰视天空 | 60 秒 | 60 | 92.84 FPS | 98.00 FPS | 71.00 至 110.00 FPS |

![国服两版在外接屏与内建屏的实际显示帧率，末两行来自实测 A](docs/rc1-cn-displays.png)

- 从大世界加载完成或切屏完成后第 10 秒开始测量。天空视角为同一进程中的独立补测，在确认转动视角后等待 10 秒再记录。补测后等待退出期间，另有一个约一秒的窗口达到 117 FPS，未计入表中结果。
- 两个版本的内建屏大世界对照期间，整机 GPU 利用率中位数均为 100%，后台还有另一个游戏进程。地点和视角尽量保持一致，未锁定相机。只有一组顺序对照，无法把帧率差异单独归因于版本、显示器或后台负载。
- v1.1.0 有 16 次定期回读，候选版有 28 次，均为 120。游戏均记录主动退出，两次解锁器都随之结束。旧版记录的游戏退出码为 0x80000101，候选版记录为 0。
- 测试结束后恢复原主屏。三块屏的排列、缩放、分辨率与刷新率均已复核。两轮退出后以及恢复主屏后，17 项配置与文件摘要均与测试前一致。

### 如何看待这些数字

每个采样窗口通常约一秒。高于 60.5 FPS 计为超过 60，119.5 至低于 120.5 FPS 计为约 120。窗口平均值无法反映逐帧最低值。实测 A 和 B 未包括关闭解锁器的对照，因此无法计算开启解锁器带来的净性能增益。[v1.1.0 历史报告](https://github.com/aiwentongxue/Genshin120-ARM64/blob/v1.1.0/VERIFICATION.md)保留其当时的测试环境和数据。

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

The release candidate launched the mainland China 7.3.0 client in two separate sessions. All 80 periodic checks returned a cap of 120. The launcher restored the cap during loading and exited with the game. Both RC sessions reported a game exit code of 0.

With a 60 Hz external monitor as primary, all four measured intervals remained at or below 60.5 displayed FPS, including 59.46 FPS in full screen on the built-in panel. CrossOver logged MSync pool warnings. Their impact was not isolated.

We then made the 120 Hz MacBook Pro panel primary before restarting each build. Both games still opened on the external monitor. After moving to the built-in panel at 3456 × 2234, the open-world averages were 69.40 FPS with v1.1.0 and 56.94 FPS with the RC. In the same RC session, looking up at the sky averaged 92.84 FPS over 60 seconds, with every window above 60.5 FPS. One later window reached 117 FPS outside that interval. No measured window reached 119.5 FPS.

Median system GPU utilization was 100% in both built-in display comparisons. Another game was running. A single sequential comparison cannot isolate the effects of version, monitor setup or workload. The original display arrangement was restored and all 17 monitored settings and file digests matched the initial values.

Global support has passed simulated tests for HoYoPlay discovery, edition selection and shortcuts. Gameplay, frame cap, displayed FPS and stability on a real Global installation remain unverified. See the [Global test guide](国际服测试说明.txt). The unsigned Windows ARM64 EXE was rebuilt byte for byte from the source archive.
