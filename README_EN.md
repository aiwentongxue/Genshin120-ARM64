# Genshin120-ARM64

[简体中文](README.md) · **English**

Launch the mainland China PC edition of Genshin Impact in CrossOver Preview on an Apple silicon Mac with a **120 FPS cap**. The standalone launcher runs as a native Windows ARM64 application. CrossArch runs the x64 game client.

[Download v1.1.0 for Windows ARM64](https://github.com/aiwentongxue/Genshin120-ARM64/releases/download/v1.1.0/Genshin120-ARM64-v1.1.0.zip) · [Latest release](https://github.com/aiwentongxue/Genshin120-ARM64/releases/latest) · [Test report](VERIFICATION.md)

## Getting started

1. Check that the mainland China PC client starts normally through the miHoYo launcher in your CrossOver Preview bottle. Use an `arm64` bottle with `CrossArch`.
2. Quit the game and any other frame rate tools. Extract the entire release ZIP outside the game installation directory.
3. Select the same bottle in CrossOver Preview. Click **Run Command**, browse to `原神120帧解锁器-ARM64.exe` and run it with no arguments. You can save the command as a launcher.
4. The program looks up the installation registered by the miHoYo launcher and starts the game. If prompted, choose the actual `YuanShen.exe` file, for example `D:\Games\Genshin Impact Game\YuanShen.exe`. Avoid macOS aliases.

The launcher runs in the background and exits when its game process closes. To use the game's original cap again, quit and start the game through the regular miHoYo launcher.

## Features and compatibility

- Fixed 120 FPS cap. There are no hotkeys or configuration files. The launcher checks the cap again when the game resets it during a scene change.
- It only changes the runtime frame cap of the game it starts. VSync, graphics quality, resolution, process priority, bottle settings and installed game files stay unchanged.
- Each launch checks the local installation manifest and client layout. No specific game version number is required. The launcher can continue working across updates as long as it can still identify one valid frame cap. Changes to the manifest format or the frame limiter may require a new release.
- Only the mainland China PC client, `YuanShen.exe`, is supported. The launcher UI is in Simplified Chinese. The Windows executable is unsigned.

| Test | Environment and results |
| --- | --- |
| Mac | Apple M2 Max, macOS 27.3 |
| Runtime | CrossOver Preview 20261211, ARM64 Wine, CrossArch, D3DMetal |
| Client and display layer | Mainland China 7.3.0, 3456 × 2234 Metal layer |
| Cap | All 70 periodic checks over approximately 35 minutes returned 120 |
| Displayed FPS | After the first 10 seconds in the open world, the next two minutes averaged 95.44 FPS across valid windows. Some windows reached about 120 FPS. |

![Measured Metal display rate during the first two-minute open-world observation](docs/overworld.png)

The in-game menu may still show 60. Actual frame rates vary with display refresh rate, sync settings and scene load. See the [test report](VERIFICATION.md) for scene changes, measurement methods and limitations.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Game not found | Select the bottle with the game installed and choose the mainland China executable manually. |
| Missing or inconsistent installation manifest | Let the update finish, then verify the installation in the miHoYo launcher. |
| Frame cap cannot be identified | The tool stops. Use the regular launcher and check for compatibility updates. |
| Game already running | Quit it normally and start again using this launcher. It only controls its own child process. |
| Check the cap | In `%LOCALAPPDATA%\Genshin120-ARM64\latest.log`, `Active: cap=120` confirms a cap readback. Measure displayed FPS separately. |

To check the local installation without launching the game, pass `--verify-client` in **Run Command**. Results go to `check.log` in the same directory. Omit the argument for normal use. The launcher falls back to the temporary directory if necessary.

## Build from source

On an Apple silicon Mac with Python 3.9 or later, run these commands in the project root.

```bash
bash scripts/build.sh
python3 scripts/package.py
```

The build script downloads and verifies [LLVM-MinGW 20261202](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261202). Building requires no game files. Find the executable under `build/` and the two archives, checksums and test report under `dist/`. Pass `--out` to the packaging script to choose a fresh output directory.

```bash
# Compatibility tests using Apple's Command Line Tools
bash tests/compatibility.sh

# Isolated tests in a temporary CrossOver Preview bottle
python3 tests/run_isolated.py 'build/原神120帧解锁器-ARM64.exe'
```

You can pass the macOS path to `YuanShen.exe` as an additional argument to test a temporary copy of the client. The copy is used for offline checks only. A stand-in application handles runtime tests. See [local measurements](docs/measurements.md) for the optional performance tools.

## Credits and license

Adapted from [xiaonian233/genshin-fps-unlock at dbdd2a1](https://github.com/xiaonian233/genshin-fps-unlock/tree/dbdd2a1959dd2f940b39328256990a23e9af890e), with compatibility work informed by [PR #61 from BaiCaiYu1123](https://github.com/xiaonian233/genshin-fps-unlock/pull/61). Thanks to the original author and contributors.

This is an unofficial project. The [MIT license](LICENSE) includes RiceCake's original copyright notice.
