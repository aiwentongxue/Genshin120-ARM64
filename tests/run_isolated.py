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
GLOBAL_KEYS = [rf'HKCU\Software\Cognosphere\HYP\{version}\hk4e_global'
               for version in ('1_0', '1_1')]
GLOBAL_PATH = r'C:\测试 客户端\国际服 目录'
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
    # Quiet build drives the same dialog resource; pop-up warnings are silent.
    resource = temp / 'version.o'
    sp.run([TOOLS/'aarch64-w64-mingw32-windres', '--codepage=65001', '-i', ROOT/'src/version.rc',
            '-O', 'coff', '-o', resource], check=True)
    flags = ['-std=c++17', '-mwindows', '-static', '-O2', '-Wall', '-Wextra',
             '-Werror', '-Wl,--no-insert-timestamp']
    for dest, defines in [(temp/'unrelated.exe', []), (fixture, ['-DSAMPLE_LAYOUT'])]:
        sp.run([TOOLS/'x86_64-w64-mingw32-clang++', *flags, *defines,
                ROOT/'tests/fixture.cpp', '-o', dest], check=True)
    sp.run([TOOLS/'aarch64-w64-mingw32-clang++', *flags, '-municode', '-s',
            '-I', ROOT/'src', ROOT/'tests/quiet.cpp', resource, '-lbcrypt', '-lcomdlg32',
            '-lshell32', '-ladvapi32', '-luser32', '-o', output], check=True)


def write_record(path, manifest):
    record = dict(fileSize=path.stat().st_size, remoteName=path.name,
                  md5=hashlib.md5(path.read_bytes()).hexdigest().upper())
    manifest.write_text(json.dumps(record, separators=(',', ':')) + '\n')


def run(base, release, game, global_game):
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
    app = 'C:\\测试 解锁器\\'+BIN
    def check(*args):
        return call(app, VERIFY, *args)
    def record(key, folder):
        if call('reg.exe','add',key,'/v','GameInstallPath','/t','REG_SZ','/d',folder,'/f') != 0:
            raise RuntimeError('unable to register synthetic test client')
    def remove(key):
        if call('reg.exe','delete',key,'/f') != 0:
            raise RuntimeError('unable to remove synthetic test entry')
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
    expect(check() == 40, 'wrong game rejected')
    metadata.write_text('miHoYo\r\n原神\r\n')
    expect(check() == 35, 'missing installation manifest rejected')
    write_record(binary, manifest)
    expect(check() == 15, 'invalid PE rejected even with matching manifest')
    if game:
        sp.run([sys.executable,ROOT/'tests/check_client.py',game],check=True)
        binary.unlink()
        shutil.copyfile(game,binary)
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
    primary = call(app, wait=False)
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
        report.unlink()
        international = drive/'测试 客户端/国际服 目录'
        resources = international/'GenshinImpact_Data'
        resources.mkdir(parents=True)
        (resources/'globalgamemanagers').write_bytes(b'test')
        appinfo = resources/'app.info'
        globe = international/'GenshinImpact.exe'
        g_manifest = international/'pkg_version'
        g_report = international/'result.txt'
        g_1_0, g_1_1 = GLOBAL_KEYS
        record(g_1_0, GLOBAL_PATH)
        checklog = log.with_name('check.log')
        if global_game:
            sp.run([sys.executable, ROOT/'tests/check_client.py', global_game],check=True)
            shutil.copyfile(global_game, globe)
            shutil.copyfile(global_game.parent/'GenshinImpact_Data/app.info', appinfo)
            shutil.copyfile(global_game.parent/'pkg_version', g_manifest)
            expect(check('--global') == 0, 'real Global package verified offline')
            globe.unlink()
            appinfo.unlink()
        shutil.copyfile(base/'standin.exe', globe)
        write_record(globe, g_manifest)
        expect(check('--global') == 14, 'Global requires its own data directory and metadata')
        appinfo.write_text('miHoYo\n原神')
        expect(check('--global') == 40, 'Global rejects CN app.info')
        appinfo.write_text('\ufeffmiHoYo\r\nGenshin Impact\r\n')
        g_manifest.write_bytes(manifest.read_bytes())
        expect(check('--global') == 35, 'Global rejects CN-only manifest')
        write_record(globe, g_manifest)
        expect(check('--global') == 0 and 'Verified Global' in checklog.read_text(), 'HoYoPlay 1_0')
        expect(check('--cn') == 11, 'CN check cannot fall back to Global')
        g_good = g_manifest.read_bytes()
        g_manifest.write_bytes(g_good+g_good)
        expect(check('--global') == 35, 'Global rejects duplicate manifest records')
        g_manifest.write_bytes(g_good)
        with globe.open('ab') as tail: tail.write(b'new test build')
        expect(check('--global') == 36, 'Global rejects stale package metadata')
        write_record(globe, g_manifest)
        expect(check('--global') == 0, 'Global accepts compatible refreshed package')
        expect(check() == 0 and 'Global valid=1' in checklog.read_text(), 'Global autodetection')
        expect(check('--cn','--global') == 2, 'mutually exclusive region switches')
        expect(check('--inspect') == 2 and check('--pick') == 2, 'conflicting check modes rejected')
        expect(call(TEST_PATH, '--cn','--cn') == 2, 'duplicate flag rejected')
        expect(call(TEST_PATH, '--global','--pick') == 41, 'wrong manual selection rejected')
        (drive/'cancel-picker').touch()
        for args in [('--cn',), ('--inspect',), ('--pick',), ('--global','--pick')]:
            expect(call(TEST_PATH, *args) == 10, 'picker cancellation ' + ' '.join(args))
        (drive/'cancel-picker').unlink()
        (drive/'picker-global').touch()
        expect(call(TEST_PATH,'--inspect') == 0 and 'Global source=picker result=0' in checklog.read_text(),
               'manual inspection verifies Global')
        expect(call(TEST_PATH,'--inspect','--cn') == 41, 'CN inspection excludes Global')
        expect(not report.exists() and not g_report.exists(), 'all checks and cancellations left games closed')

        def launched(name, args, primary_report, other_report, label):
            expect(call(name, *args) == 0 and primary_report.exists() and not other_report.exists()
                   and 'finished cap=120' in primary_report.read_text()
                   and primary_report.read_text().count('verified cap=120') == 4
                   and 'confirmed=1 writes=4' in log.read_text(), label)
            primary_report.unlink()

        launched(app, [], g_report, report, 'unmodified release launches only Global automatically')
        record(g_1_1, GLOBAL_PATH.replace('\\','/'))
        stale = drive/'旧安装'
        stale.mkdir()
        (stale/'GenshinImpact.exe').write_bytes(b'alias')
        record(g_1_0, r'C:\旧安装')
        expect(check('--global') == 0 and 'result=12' in checklog.read_text() and
               'Global valid=1' in checklog.read_text(), 'stale 1_0 does not shadow valid 1_1')
        record(g_1_0, GLOBAL_PATH)
        expect(check('--global') == 0 and checklog.read_text().count('Verified Global') == 1,
               'duplicate path in different registry keys and views verified once')
        record(KEY, REG_PATH)
        appinfo.write_text('miHoYo\nwrong')
        expect(check('--global') == 40, 'Global check does not fall back to valid CN')
        expect(check() == 0 and 'CN valid=1' in checklog.read_text() and
               'Global valid=0' in checklog.read_text(), 'bad Global does not hide CN')
        appinfo.write_text('miHoYo\nGenshin Impact')
        expect(check() == 0 and 'CN valid=1' in checklog.read_text()
               and 'Global valid=1' in checklog.read_text(), 'two valid clients checked without dialog')
        expect(check('--GLOBAL') == 0 and 'Verified CN' not in checklog.read_text(),
               'case-insensitive Global switch filters CN')
        expect(call(app, '--cn', VERIFY) == 0 and 'Verified Global' not in checklog.read_text(),
               'options in reverse order filter Global')
        expect(call(TEST_PATH) == 10 and not g_report.exists() and not report.exists(),
               'actual dual-client dialog cancels without launch')
        for flag, yes, no in [('cn',report,g_report), ('global',g_report,report)]:
            marker = drive/('choose-'+flag)
            marker.touch()
            launched(TEST_PATH, [], yes, no, 'dialog button selects '+flag)
            marker.unlink()
            launched(app, ['--'+flag], yes, no, 'release shortcut selects '+flag)
        expect(call(TEST_PATH) == 10, 'no remembered server after shortcut or previous selection')
        expect(call(TEST_PATH,'--global','--inspect') == 0 and
               'Selected Global' in checklog.read_text() and not g_report.exists(),
               'global inspect switch combined with region filter')
        expect(call(TEST_PATH,'--cn','--pick') == 41 and not g_report.exists(),
               'picked Global cannot override CN shortcut')
        launched(TEST_PATH, ['--pick'], g_report, report, 'manual pick overrides both records')
        (drive/'picker-global').unlink()
        expect(call(TEST_PATH,'--inspect') == 0 and 'CN source=picker result=0' in checklog.read_text()
               and not report.exists() and not g_report.exists(), 'manual CN inspection without launch')
        metadata.write_text('miHoYo\nGenshin Impact')
        expect(check('--cn') == 40, 'CN rejects Global app.info')
        expect(check() == 0 and 'CN valid=0' in checklog.read_text() and
               'Global valid=1' in checklog.read_text(), 'bad CN does not hide Global')
        metadata.write_text('miHoYo\n原神')
        remove(KEY)
        shutil.copytree(international, drive/'另一个国际服')
        record(g_1_0, r'C:\另一个国际服')
        expect(check('--global') == 0 and 'Global valid=2' in checklog.read_text(),
               'two separate Global installations detected')
        (drive/'cancel-picker').touch()
        expect(call(TEST_PATH,'--global') == 10 and not g_report.exists(),
               'two copies of one edition require a manual decision')
        (drive/'cancel-picker').unlink()
        remove(g_1_0)
        remove(g_1_1)
        expect(check() == 11, 'fixture registrations fully removed')
        record(g_1_0, r'Z:\no-such-folder')
        record(g_1_1, r'C:\missing')
        expect(check('--global') == 11, 'no guessed directories after unavailable records')
        remove(g_1_0)
        remove(g_1_1)
        expect(not any(list(path.glob('*.ini')) for path in (dest,bundle,international)), 'no INI files created')
    finally:
        if log.exists(): print(log.read_text(), end='')
        # Wait only for the test bottle. No other running Wine instance is targeted.
        sp.run([CX/'wine','--bottle',BOTTLE,'--no-update','--wait-all'],env=env,timeout=75,check=True)


if __name__ == '__main__':
    if not 2 <= len(sys.argv) <= 4:
        sys.exit('run_isolated.py release.exe [path/to/YuanShen.exe] [path/to/GenshinImpact.exe]')
    release = Path(sys.argv[1]).resolve(strict=True)
    games = {}
    for path in sys.argv[2:]:
        file = Path(path).resolve(strict=True)
        name = file.name.lower()
        if name not in ('yuanshen.exe', 'genshinimpact.exe') or name in games:
            sys.exit('Pass a single path for each PC edition')
        games[name] = file
    with tempfile.TemporaryDirectory(prefix='GI120-Isolated-') as tmp:
        run(Path(tmp).resolve(), release, games.get('yuanshen.exe'), games.get('genshinimpact.exe'))
    print('All isolated tests completed.')
