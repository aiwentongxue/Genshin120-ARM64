#!/usr/bin/env python3
"""ARM64 launcher + x64 dummy on CrossArch. Runs in a fresh, private bottle only."""
from pathlib import Path
import hashlib
import os
import json
import shutil
import subprocess as sp
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
CX = Path('/Applications/CrossOver Preview.app/Contents/SharedSupport/CrossOver/bin')
BIN = '原神120帧解锁器-ARM64.exe'
KEY = r'HKCU\Software\miHoYo\HYP\1_1\hk4e_cn'
REG_PATH = r'C:\测试 客户端\目录 含空格'
TEST_PATH = r'C:\测试 解锁器\控制器.exe'
BOTTLE = 'GI120-CrossArch-Only'
VERIFY = '--verify-client'
TOOLS = Path(sp.check_output(['bash', str(ROOT/'scripts/toolchain.sh')], text=True).strip())/'bin'


def expect(ok, explanation):
    if not ok:
        raise RuntimeError(explanation)
    print('PASS', explanation, flush=True)


def compile_test(temp, fixture, output):
    # Quiet build only substitutes UI responses. It uses the identical CN checks.
    flags = ['-std=c++17', '-mwindows', '-static', '-O2', '-Wall', '-Wextra',
             '-Werror', '-Wl,--no-insert-timestamp']
    for dest, defines in [(temp/'unrelated.exe', []), (fixture, ['-DSAMPLE_LAYOUT'])]:
        sp.run([TOOLS/'x86_64-w64-mingw32-clang++', *flags, *defines,
                ROOT/'tests/fixture.cpp', '-o', dest], check=True)
    sp.run([TOOLS/'aarch64-w64-mingw32-clang++', *flags, '-municode', '-s',
            '-I', ROOT/'src', ROOT/'tests/quiet.cpp', '-lbcrypt', '-lcomdlg32',
            '-lshell32', '-ladvapi32', '-luser32', '-o', output], check=True)


def write_record(path, manifest):
    record = dict(fileSize=path.stat().st_size, remoteName='YuanShen.exe',
                  md5=hashlib.md5(path.read_bytes()).hexdigest().upper())
    manifest.write_text(json.dumps(record, separators=(',', ':')) + '\n')


def run(base, release, game):
    env = dict(os.environ, CX_BOTTLE_PATH=str(base))
    env.pop('WINEPREFIX', None)
    env.pop('CX_BOTTLE', None)
    sp.run([CX/'cxbottle','--bottle',BOTTLE,'--create','--template','win10_64',
        '--winearch','arm64','--param','EnvironmentVariables:CX_X86_EMULATOR=crossarch',
        '--param','EnvironmentVariables:CX_GRAPHICS_BACKEND=d3dmetal'],env=env,check=True,timeout=180)
    iso = base/BOTTLE
    config = (iso/'cxbottle.conf').read_text()
    expect('"WineArch" = "arm64"' in config and '"CX_X86_EMULATOR" = "crossarch"' in config,
           'new CrossArch bottle under private directory')
    drive = iso/'drive_c'
    dest = drive/'测试 客户端/目录 含空格'
    binary = dest/'YuanShen.exe'
    log = drive/'users/crossover/AppData/Local/Genshin120-ARM64/latest.log'
    bundle = drive/'测试 解锁器'
    bundle.mkdir()
    dest.mkdir(parents=True)
    shutil.copyfile(release, bundle/BIN)
    command = [CX/'wine','--bottle',BOTTLE,'--no-update','--no-gui','--cx-app']
    def call(name, *args, wait=True):
        child = sp.Popen(command+[name,'--',*args], env=env, stdout=sp.DEVNULL)
        if not wait: return child
        return child.wait(timeout=75)
    def check():
        return call('C:\\测试 解锁器\\'+BIN, VERIFY)
    # Exercise both supported layouts, including the legacy form, on the same
    # Windows ARM64 target as the release, without needing an old game binary.
    sp.run([TOOLS/'aarch64-w64-mingw32-clang++', '-std=c++17', '-O2', '-static',
            '-Wall', '-Wextra', '-Werror', '-I', ROOT/'src', ROOT/'tests/compatibility.cpp',
            '-o', bundle/'兼容检查.exe'], check=True)
    expect(call(r'C:\测试 解锁器\兼容检查.exe') == 0,
           'portable layout and manifest suite also passed on Windows ARM64')
    expect(check() == 11, 'missing installation path')
    expect(call('reg.exe','add',KEY,'/v','GameInstallPath','/t','REG_SZ','/d',REG_PATH,'/f') == 0,
           'fixture registry registration')
    expect(check() == 11, 'missing executable at configured path')
    binary.write_bytes(b'not a Windows executable')
    expect(check() == 12, 'Finder alias or undersized file rejected')
    data = dest/'YuanShen_Data'
    data.mkdir()
    metadata = data/'app.info'
    manifest = dest/'pkg_version'
    ini = dest/'config.ini'
    binary.write_bytes(b'\x00'*4096)
    expect(check() == 14, 'missing game metadata rejected')
    (data/'globalgamemanagers').write_bytes(b'test')
    metadata.write_text('miHoYo\nwrong client')
    expect(check() == 14, 'wrong game rejected')
    metadata.write_text('miHoYo\r\n原神\r\n')
    expect(check() == 35, 'missing installation manifest rejected')
    write_record(binary, manifest)
    expect(check() == 15, 'invalid PE rejected even with matching manifest')
    if game:
        sp.run([sys.executable,ROOT/'tests/check_client.py',game],check=True)
        binary.unlink()
        sp.run(['/bin/cp','-c',game,binary],check=True)
        shutil.copyfile(game.parent/'YuanShen_Data/app.info', metadata)
        shutil.copyfile(game.parent/'pkg_version', manifest)
        # The original game is read only. The disposable clone is never started.
        expect(check() == 0, 'real client verified at Unicode path with spaces, no config.ini')
        ini.write_text('[General]\ngame_version=99.99.0\n')
        expect(check() == 0, 'unknown future version label accepted for compatible game content')
        ini.unlink()
        with binary.open('r+b') as fake:
            fake.seek(-1,2)
            old = fake.read(1)[0]
            fake.seek(-1,2)
            fake.write(bytes([old ^ 1]))
        expect(check() == 36, 'same-length one-byte difference rejected')
        binary.unlink()
    compile_test(base, base/'standin.exe', bundle/'控制器.exe')
    shutil.copyfile(base/'unrelated.exe', binary)
    write_record(binary, manifest)
    ini.write_text('[General]\ngame_version=7.2.0\n')
    expect(check() == 37, 'valid x64 GUI executable with no frame-cap reference rejected')
    ini.unlink()
    shutil.copyfile(base/'standin.exe', binary)
    write_record(binary, manifest)
    good = manifest.read_bytes()
    manifest.write_bytes(good+good)
    expect(check() == 35, 'duplicate manifest records rejected')
    manifest.write_bytes(good)
    expect(check() == 0 and 'float_refs=2 unique=1' in log.with_name('check.log').read_text(),
           'two references to one guarded test field, independent of executable size')
    report = dest/'result.txt'
    expect(not report.exists(), 'verification never launched the stand-in')
    with binary.open('ab') as out:
        out.write(b'updated package size')
    expect(check() == 36, 'stale file size rejected')
    write_record(binary, manifest)
    expect(check() == 0, 'new size and hash accepted with refreshed local record')
    primary = call('C:\\测试 解锁器\\'+BIN, wait=False)
    start = time.monotonic()
    while not report.exists() and primary.poll() is None and time.monotonic() - start < 20:
        time.sleep(.1)
    try:
        expect(report.exists(), 'unmodified release started x64 stand-in in requested working directory')
        expect(call(TEST_PATH) == 18, 'duplicate controller refused')
        expect(primary.wait(timeout=60) == 0, 'clean exit and controller shutdown')
        output = report.read_text()
        print(output, end='')
        expect(output.count('verified cap=120') == 4 and 'finished cap=120' in output and
               'bad-sentinel' not in output and output.count('guards=111222,333444 priority=32') == 6,
               '60, 45, 30, 60 to fixed 120, sentinel, adjacent data and priority preserved')
        expect('confirmed=1 writes=4' in log.read_text(), 'readback and exact write count')
        report.unlink()
        (dest/'exit-nonzero').touch()
        expect(call(TEST_PATH) == 0 and 'exit=65 confirmed=1' in log.read_text(),
               'nonzero child exit does not leave controller running')
        (dest/'exit-nonzero').unlink()
        report.unlink()
        (dest/'exit-early').touch()
        expect(call(TEST_PATH) in (23, 25), 'early exit handled')
        (dest/'exit-early').unlink()
        (dest/'reject').touch()
        expect(call(TEST_PATH) == 32, 'unexpected value stops controller')
        for _ in range(60):
            if report.exists() and 'invalid-preserved' in report.read_text(): break
            time.sleep(.1)
        expect('invalid-preserved cap=77' in report.read_text(), 'unexpected value and child preserved')
        (dest/'reject').unlink()
        report.unlink()
        # A user-launched game is never attached to or closed by a second launcher.
        existing = sp.Popen(command[:-1]+['--workdir',REG_PATH,'--cx-app',
                    REG_PATH+r'\YuanShen.exe'],env=env,stdout=sp.DEVNULL)
        for _ in range(100):
            if report.exists() or existing.poll() is not None: break
            time.sleep(.1)
        expect(report.exists() and call(TEST_PATH) == 20, 'a separately running game is refused')
        expect(existing.wait(timeout=20) == 4 and 'timeout cap=60' in report.read_text(),
               'no change to an independently started game')
        report.unlink()
        expect(call(TEST_PATH,'--fps=144') == 2 and not report.exists(), 'no FPS option accepted')
        expect(call('reg.exe','delete',KEY,'/f') == 0, 'remove fixture registry key')
        (drive/'cancel-picker').touch()
        expect(call(TEST_PATH) == 10 and not report.exists(), 'simulated picker cancellation')
        (drive/'cancel-picker').unlink()
        expect(call(TEST_PATH) == 0 and 'source=picker result=0' in log.read_text() and
               'finished cap=120' in report.read_text(), 'manual selection path using test dialog response')
        expect(check() == 11, 'manual choice did not persist an installation record')
        expect(not list(dest.glob('*.ini')) and not list(bundle.glob('*.ini')), 'no INI files created')
    finally:
        if log.exists(): print(log.read_text(), end='')
        # Wait only for the test bottle. No other running Wine instance is targeted.
        sp.run([CX/'wine','--bottle',BOTTLE,'--no-update','--wait-all'],env=env,timeout=75,check=True)


if __name__ == '__main__':
    if len(sys.argv) not in (2,3): sys.exit('run_isolated.py release.exe [path/to/YuanShen.exe]')
    release = Path(sys.argv[1]).resolve(strict=True)
    game = Path(sys.argv[2]).resolve(strict=True) if len(sys.argv)==3 else None
    with tempfile.TemporaryDirectory(prefix='GI120-Isolated-') as tmp:
        run(Path(tmp).resolve(), release, game)
    print('All isolated tests completed.')
