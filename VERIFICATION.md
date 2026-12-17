# Genshin120-ARM64 v1.1.0 · 实测报告 / Verification

[在线查看图表 / View charts on GitHub](https://github.com/aiwentongxue/Genshin120-ARM64/blob/v1.1.0/VERIFICATION.md)

## 结论

原神 PC 国服 7.3.0 的运行时帧率上限从 60 调整为 120。约 35 分钟游戏过程中，70 次定期回读均为 120。进入场景时游戏有时会重设上限，解锁器会重新核对并恢复到 120。

在 20 分钟的 Metal 采样期间，客户端记录了 8 次场景加载完成。首次进入大世界 10 秒后开始统计，随后两分钟内有效窗口的加权平均显示帧率为 **95.44 FPS**。第 6 次加载后的一分钟平均为 **117.26 FPS**。实际帧率随场景变化。

## 环境 / Test setup

| 项目 / Item | 配置 / Configuration |
| --- | --- |
| Mac | Apple M2 Max · macOS 27.3 |
| CrossOver Preview | 20261211 · 27.0.0.41428 |
| Runtime | ARM64 Wine · CrossArch · D3DMetal · MSync |
| Client | 原神 PC 国服 / Mainland China PC 7.3.0 · x64 |
| Metal display layer | 3456 × 2234 |
| Launcher | PE32+ · Windows ARM64 GUI · LLVM-MinGW 20261202 · 未签名 / Unsigned |

## 实际显示帧率 / Displayed frame rates

| 场景 / Load | 加载后区间 / Seconds after load | 有效窗口 / Windows | 加权平均 / Mean FPS | 窗口中位数 / Median FPS | 约 120 FPS 的窗口 / Near 120 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 大世界 / Open world | 10–130 | 91 | 95.44 | 97.00 | 10 |
| 第 2 次 / 2nd | 10–70 | 57 | 82.62 | 69.29 | 6 |
| 第 4 次 / 4th | 10–40 | 30 | 101.87 | 103.78 | 6 |
| 第 6 次 / 6th | 10–70 | 60 | 117.26 | 120.00 | 45 |
| 第 7 次 / 7th | 10–40 | 24 | 109.33 | 118.23 | 10 |
| 第 8 次 / 8th | 10–40 | 27 | 103.97 | 104.31 | 0 |

![首次进入大世界 / Open world](docs/overworld.png)

![第二次场景加载后 / After the second load](docs/scene-change.png)

## 方法与限制

- 通过进程打开的国服客户端文件确认渲染进程。使用 `metalperftrace` 记录该进程具名的单一 Metal 图层。排除启动、登录和每次加载后的前 10 秒。第 3、5 次加载后可用时间不足 30 秒，未列入表中。
- 表中每次加载只列一个区间。用显示间隔总数除以累计间隔时长计算加权平均。首次两分钟区间内有效间隔累计约 98.07 秒，缺测时段留空。窗口均值在 119.5 至 120.5 FPS 之间计为约 120。
- 第二个区间与另一个临时容器的测试部分重叠。没有另跑同版本的原版对照，数值用于说明本次显示效果，不能据此计算性能提升比例或逐帧低帧率。
- 图形设置、游戏主程序和容器配置经核对保持一致。测试期间 CrossOver 曾报告 MSync 资源池警告，仍能读取上限和显示帧率，未调整 MSync。运行结束后未发现残留进程，实际退出顺序未单独确认。
- 32 项兼容性检查和 37 项隔离检查通过。覆盖安装校验、中文路径、重复启动、场景重设、异常值和退出清理。新旧识别方式均使用合成样本验证。实机游戏版本仅为国服 7.3.0。

## English summary

All 70 periodic checks over approximately 35 minutes returned a cap of 120 FPS. The launcher restored the cap when the game reset it. Measured display rates exceeded 60 FPS and reached about 120 FPS in some windows.

During 20 minutes of Metal capture, the client completed eight scene loads. The table shows one eligible interval per load. We excluded the first 10 seconds after each load. Loads 3 and 5 left less than 30 seconds for observation. We used the game's named Metal layer and calculated the weighted mean by dividing the interval count by the sum of measured interval durations. Missing samples were left blank. The first two-minute observation contained 98.07 seconds of measured intervals. Near 120 means a window average from 119.5 up to but excluding 120.5 FPS.

The second interval partly overlapped an isolated test. No same-version baseline was recorded, so these results describe observed FPS without estimating a performance gain. Graphics settings, the game executable and bottle configuration were unchanged. CrossOver reported MSync pool warnings during the session. No processes remained afterward. Shutdown order was verified separately in isolated tests.

All 32 compatibility checks and 37 isolated checks passed. Both recognized layouts were tested with synthetic inputs. In-game testing covered mainland China 7.3.0 only. A future change to the client layout or manifest may require an update.

## 文件核对 / File identity

The rebuilt EXE matched the tested executable byte for byte. SHA-256 for `原神120帧解锁器-ARM64.exe`

```text
164107f2cfca03854337479b6061f0beb83f460caaf10ce8c1bfae9d1aa75778
```

[项目主页 / Project](https://github.com/aiwentongxue/Genshin120-ARM64) · [v1.1.0 Release](https://github.com/aiwentongxue/Genshin120-ARM64/releases/tag/v1.1.0)
