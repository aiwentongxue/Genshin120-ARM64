# 本地测量与复算 / Local measurements

[实测摘要与图表 / Published results](../VERIFICATION.md)

以下工具用于本地复测，运行解锁器无需安装这些工具。发布包仅提供实测摘要和两张图。日志、配置摘要和原始数据请保存在本地。

These optional tools use your own measurements. Keep logs, configuration digests and raw samples local. The release includes the summary and charts.

## 测量 / Capture

在装有 `metalperftrace` 的 Mac 上，将游戏渲染进程的 macOS PID 传给采集脚本。使用一个新的输出文件。脚本核对进程名称及打开的客户端文件，在游戏进程退出时停止。

Use the macOS PID of the Windows game renderer. Choose a fresh output filename. The script checks the process identity and open client file, and stops if the renderer exits.

```bash
mkdir -p local-measurements
python3 scripts/measure.py "$GAME_PID" local-measurements/session.ndjson --seconds 180
python3 scripts/summarize.py --convert local-measurements/session.ndjson
```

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

`scripts/plot.py` 用于复现本项目的两个图表版式，需要两个标签分别为 `大世界加载后 10–130 秒` 和 `第二场景加载后 10–70 秒` 的区间，以及支持 SVG 的 macOS `sips`。只在自己的测量目录中运行，原有同名图表会被更新。

To use `python3 scripts/plot.py --report local-measurements`, provide the two interval labels above and use macOS with SVG support in `sips`. The script replaces its chart files in that folder.

## 配置核对 / Compare settings

`scripts/snapshot.py` 接受两个 macOS 目录参数，依次为容器目录和游戏安装目录。输出只用于本地比对。使用前后在相同条件下采集，再比对对应项目。

`scripts/snapshot.py` takes the bottle directory and game directory as macOS paths. Compare the resulting digests locally under the same conditions.

```bash
python3 scripts/snapshot.py "$BOTTLE_DIR" "$GAME_DIR" > local-measurements/before.json
```
