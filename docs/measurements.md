# 本地测量与复算 / Local measurements

[实测摘要与图表 / Published results](../VERIFICATION.md)

以下工具用于本地复测，运行解锁器无需安装这些工具。本次图表来自国服测试，v1.1.0 的[历史结果](v1.1.0.md)单独保留。日志、配置摘要和原始数据请保存在本地。

These optional tools use your own measurements. Keep logs, configuration digests and raw samples local. All current charts use the mainland China client. See the separate [v1.1.0 results](v1.1.0.md) for historical comparisons.

## 测量 / Capture

最好在游戏进程出现后立刻开始采集。晚启动时可能缺少图层名称和尺寸，脚本会丢弃这类窗口。在装有 `metalperftrace` 的 Mac 上，将游戏渲染进程的 macOS PID 传给采集脚本。使用一个新的输出文件。脚本核对进程名称及打开的客户端文件，在游戏进程退出时停止。

Start capture as soon as the renderer appears. Samples without layer names or dimensions are discarded. Use the macOS PID of the Windows game renderer. Choose a fresh output filename. The script checks the process identity and open client file, and stops if the renderer exits.

```bash
mkdir -p local-measurements
python3 scripts/measure.py "$GAME_PID" local-measurements/session.ndjson --seconds 180
python3 scripts/summarize.py --convert local-measurements/session.ndjson
```

采集器自动区分国服和国际服。可添加参数 `--region cn` 或 `--region global` 限制采样对象。进程名称和打开的游戏文件都须与所选客户端相符。请给每次测量指定独立目录。CSV 的 region 列和图表标题会区分两服。没有该列的旧采样按国服处理。

The collector identifies the PC edition automatically. Optionally restrict it with --region cn or --region global. The process and its open executable must agree. Use separate folders for each recording. The CSV and charts identify the edition. Captures from v1.1.0 default to mainland China.

### 多显示器 / Multiple displays

分别记录启动时的主屏、游戏实际所在屏幕、刷新率和全屏或窗口模式。切屏后把新尺寸的样本划为独立区间，跳过最初 10 秒。如果两个显示器分辨率相同，单凭图层尺寸无法识别屏幕。测试不同版本时保持视角、画质与后台负载尽量一致。

Record the primary display at launch, the screen that actually shows the game, refresh rate and window mode. After moving the game, start a separate interval and skip the first 10 seconds. Layer dimensions alone cannot distinguish screens with the same resolution. Keep the camera, graphics settings and background workload as consistent as possible between builds.

## 统计 / Summarize

转换后的 `Metal窗口采样.csv` 只保留具名的单图层窗口。在同一目录创建 UTF-8 文件 `统计区间.csv`。首行使用以下列名。

The converted `Metal窗口采样.csv` keeps named single-layer windows. Create a UTF-8 file named `统计区间.csv` in the same folder with this header.

```csv
label,begin,end,pid,width,height
```

每个区间填一行。起止时间使用带时区的 ISO 8601 格式，包含开始时刻，排除结束时刻。PID 和图层宽高须与采样文件一致。可用 `--report` 指定其他目录。

Add one row per interval. Use ISO 8601 timestamps with a UTC offset. The start is inclusive and the end exclusive. Match the PID, width and height to the sample file. Use `--report` to select another folder.

```bash
python3 scripts/summarize.py --report local-measurements
```

`scripts/plot.py` 用于复现本项目的两个图表版式，支持标签为 `大世界加载后 10–130 秒`、`第二场景加载后 10–70 秒`、`窗口模式切换后 10–130 秒` 或 `内建屏切换后 10–130 秒` 的区间，可选择其中一个或多个。绘图需要支持 SVG 的 macOS `sips`。只在自己的测量目录中运行，原有同名图表会被更新。

To use `python3 scripts/plot.py --report local-measurements`, provide one or more interval labels above and use macOS with SVG support in `sips`. The script replaces its chart files in that folder.

## 配置核对 / Compare settings

`scripts/snapshot.py` 接受两个 macOS 目录参数，依次为容器目录和游戏安装目录。输出只用于本地比对。使用前后在相同条件下采集，再比对对应项目。

`scripts/snapshot.py` takes the bottle directory and game directory as macOS paths. Compare the resulting digests locally under the same conditions.

```bash
python3 scripts/snapshot.py "$BOTTLE_DIR" "$GAME_DIR" > local-measurements/before.json
```

同一目录有两份客户端时，用 --region cn 或 --region global 指定要核对的版本。仅比较对应游戏的注册表项。缺失或无法解析的设置标为 unavailable，不能视为已核验。仅比较可用的摘要，不对外分享原始配置。

When both executables are present in one directory, specify --region cn or --region global. The snapshot reads only the matching game settings. Missing or ambiguous values appear as unavailable and cannot establish that settings were unchanged. Keep raw configuration local.
