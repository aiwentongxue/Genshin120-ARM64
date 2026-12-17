# Genshin120-ARM64

[简体中文](README.md) · **English** · [Verification](VERIFICATION.md) · [Global test guide](国际服测试说明.txt)

Launch either the mainland China or Global PC edition of Genshin Impact with a **120 FPS cap** on an Apple silicon Mac. One Windows ARM64 executable runs in a CrossOver Preview ARM64 Wine bottle. CrossArch runs the x64 game.

**[Download v1.2.0-rc.1 for both editions (Windows ARM64 ZIP)](https://github.com/aiwentongxue/Genshin120-ARM64/releases/download/v1.2.0-rc.1/Genshin120-ARM64-v1.2.0-rc.1.zip)** · [Release notes and checksums](https://github.com/aiwentongxue/Genshin120-ARM64/releases/tag/v1.2.0-rc.1) · [Stable v1.1.0 for mainland China](https://github.com/aiwentongxue/Genshin120-ARM64/releases/tag/v1.1.0)

The release candidate has been tested in the mainland China 7.3.0 game. Global support has passed simulated client tests. Launch, frame rate and stability on the real Global client still need verification. Use `--global --inspect` to check your Global installation before launch.

**Mainland China results** · With the MacBook Pro’s 120 Hz panel set as primary, we moved the game to that panel and tested in full screen. The two-minute open-world average was 56.94 FPS. Looking up at the sky in the same session averaged 92.84 FPS for one minute, with a peak of 110 FPS in a one-second window. All 80 periodic cap checks across the two RC sessions returned 120. See the [display comparison and test conditions](VERIFICATION.md).

## Get started

1. Select an ARM64 bottle with CrossArch. Finish any game update and check that the official launcher can start the game.
2. Quit the game and any other frame rate tools. Extract the binary ZIP outside the game directory. Keep your previous build for rollback.
3. In the same bottle, choose **Run Command** and select **原神120帧解锁器-ARM64.exe**. Leave the arguments blank for automatic selection.
4. A single valid client starts immediately. When both editions are present, choose one each time. If asked for a file, select the actual game executable below. Avoid Finder aliases and launcher programs.

| Edition | Game executable | Shortcut argument |
| --- | --- | --- |
| Mainland China | `YuanShen.exe` | `--cn` |
| Global | `GenshinImpact.exe` | `--global` |

For two shortcuts in the same bottle, save the command twice with a different argument each time. A shortcut only accepts the requested edition. If you use separate bottles, run the same executable in each respective bottle.

The launcher stays in the background and exits with the game. To restore the original cap, quit the game and start it with the official launcher.

## Launch and check options

| Arguments | Action |
| --- | --- |
| None | Discover registered clients in this bottle |
| `--cn` or `--global` | Restrict all actions to the selected edition |
| `--pick` | Select a game executable manually and start it |
| `--inspect` | Inspect a manually selected executable and display the result without launching |
| `--verify-client` | Check registered clients silently without launching and write `check.log` |

Combine at most one edition and one mode. For example, use **`--global --inspect`** to check a Global installation or **`--cn --verify-client`** to check a registered mainland China installation. Neither check mode sets the cap. The silent check returns 0 if at least one installation in scope passes. See the individual CN and Global results in the log.

The launcher reads local miHoYo and HoYoPlay records. It skips stale paths and groups duplicate records. If there are several valid copies of the same edition, select one manually. The selection is never saved to the registry.

## Behavior and compatibility

- The cap is fixed at 120 FPS with no hotkeys or configuration file. The launcher checks again when the game resets its cap during scene changes.
- Only the runtime cap of the game started by this launcher is adjusted. VSync, graphics, resolution, priority, Wine environment and installed game files are left unchanged.
- Compatibility is based on local resources, the installation manifest and client layout. There is no game version allowlist. The local manifest checks file consistency. Future changes can require an update.
- The launcher does not take over a running game. Use one client at a time in each bottle. It stops on failed checks or denied access and does not bypass anti-cheat.
- This unofficial launcher is unsigned and its UI is in Simplified Chinese. Runtime modifications may carry account risk.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Client not found | Check the bottle and drive mapping. Try `--inspect` followed by `--pick`. |
| Wrong client appears | Check the desired edition with `--cn` or `--global`. |
| Invalid resources, metadata or manifest | Wait for updates to finish and verify files using the official launcher. Leave the files intact. |
| Unique frame cap cannot be confirmed | Start through the official launcher until compatibility is restored. |
| Game already running | Quit the game and any previous limiter normally before retrying. |
| Menu still shows 60 | Check Selected, `Active: cap=120` and `Sample cap=120` in `latest.log`. Displayed FPS also depends on workload, refresh rate and synchronization. |
| FPS stays near 60 on a high-refresh display | Check which screen actually shows the game. The game can open on a 60 Hz external screen even when the built-in panel is primary. Move the game to the intended display, return to full screen and compare the same scene. |

Check **%LOCALAPPDATA%\Genshin120-ARM64** for `latest.log` during normal launches and `check.log` during inspection. If unavailable, look in the temporary directory. A new run of the same kind refreshes that log.

## Build and test

Use Python 3.9 or later and Apple Command Line Tools on an Apple silicon Mac.

~~~bash
bash scripts/build.sh
bash tests/compatibility.sh
python3 tests/fixture_files.py
python3 tests/test_measurements.py
python3 tests/run_isolated.py 'build/原神120帧解锁器-ARM64.exe'
python3 scripts/package.py
~~~

The build downloads and verifies [LLVM-MinGW 20261202](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261202). Building and simulated tests require no game files. The isolated suite requires CrossOver Preview. Optionally append the macOS paths of either or both game executables to verify temporary copies. Runtime tests start synthetic programs only.

Find the EXE in build and the binary and source archives under dist. Pass `--out` to choose a fresh output directory. See [measurement tools](docs/measurements.md) and [historical v1.1.0 results](docs/v1.1.0.md).

## Credits and license

Adapted from [xiaonian233/genshin-fps-unlock at dbdd2a1](https://github.com/xiaonian233/genshin-fps-unlock/tree/dbdd2a1959dd2f940b39328256990a23e9af890e), with compatibility work informed by [PR #61 from BaiCaiYu1123](https://github.com/xiaonian233/genshin-fps-unlock/pull/61). Thanks to the contributor of Genshin120-Global-ARM64 1.1.0-g1 for the Global installation records, resource identification and test cases.

The [MIT license](LICENSE) includes RiceCake's original copyright notice.
