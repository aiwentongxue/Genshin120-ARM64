#!/usr/bin/env python3
"""Package the Windows build and a strictly selected public source tree."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import stat
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.2.0-rc.1'
NAME = 'Genshin120-ARM64'
TITLE = f'{NAME}-v{VERSION}'
EXE = '原神120帧解锁器-ARM64.exe'

# Keep local test output, user data and other files out of source releases,
# including when the packager is run without a Git checkout.
PUBLIC_FILES = (
    '.gitignore', 'LICENSE', 'README.md', 'README_EN.md', 'VERIFICATION.md', '使用说明.txt',
    '国际服测试说明.txt',
    'docs/v1.1.0.md', 'docs/measurements.md', 'docs/overworld.png', 'docs/scene-change.png',
    'docs/rc1-cn-displays.png',
    'docs/rc1-cn-world.png', 'docs/rc1-cn-teleport.png', 'docs/rc1-cn-window.png', 'docs/rc1-cn-builtin.png',
    'src/client_layout.h', 'src/limit.h', 'src/main.cpp', 'src/package_record.h',
    'src/platform.h', 'src/profiles.h', 'src/discovery.h', 'src/resource.h', 'src/version.rc',
    'scripts/build.sh', 'scripts/measure.py', 'scripts/package.py', 'scripts/plot.py',
    'scripts/snapshot.py', 'scripts/summarize.py', 'scripts/toolchain.sh',
    'tests/audit_binary.py', 'tests/check_client.py', 'tests/compatibility.cpp',
    'tests/compatibility.sh', 'tests/fixture.cpp', 'tests/fixture_files.py', 'tests/quiet.cpp',
    'tests/run_isolated.py', 'tests/test_measurements.py',
)


def checksum_file(files):
    return ''.join(f'{sha256(data).hexdigest()}  {name}\n'
                   for name, data in files.items()).encode('utf-8')


def zip_bytes(contents):
    output = BytesIO()
    with ZipFile(output, 'w') as archive:
        for name, data in sorted(contents.items()):
            entry = ZipInfo(name, (2026, 12, 17, 0, 0, 0))
            entry.create_system = 3
            mode = 0o755 if name.endswith(('.exe', '.sh')) else 0o644
            entry.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(output) as archive:
        if sorted(archive.namelist()) != sorted(contents) or archive.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
        for name, data in contents.items():
            if archive.read(name) != data:
                raise ValueError(f'ZIP mismatch in {name}')
    return output.getvalue()


def put(path, data):
    if path.is_symlink():
        raise ValueError(f'Refusing a symbolic link at {path}')
    if path.exists():
        if path.read_bytes() == data:
            return
        raise FileExistsError(f'Choose a fresh output directory to avoid overwriting {path}')
    with path.open('xb') as stream:
        stream.write(data)
    path.chmod(0o755 if path.suffix == '.exe' else 0o644)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=ROOT/'build')
    parser.add_argument('--out', type=Path, default=ROOT/'dist')
    args = parser.parse_args()
    target = args.out.resolve()
    program = args.build/EXE
    if not program.is_file() or program.is_symlink():
        parser.error('Run bash scripts/build.sh before packaging.')
    tool = Path(subprocess.check_output(['bash', ROOT/'scripts/toolchain.sh'], text=True).strip())
    subprocess.run([sys.executable, ROOT/'tests/audit_binary.py',
                    tool/'bin/llvm-readobj', program], check=True)
    public = {}
    for name in PUBLIC_FILES:
        path = ROOT/name
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f'Missing or linked source file {name}')
        public[name] = path.read_bytes()
    binary = {EXE: program.read_bytes(), **{path: public[path] for path in
             ('使用说明.txt', '国际服测试说明.txt', 'LICENSE')}}
    binary['SHA256SUMS.txt'] = checksum_file(binary)
    archives = {
        TITLE+'.zip': zip_bytes({TITLE+'/'+n: b for n, b in binary.items()}),
        TITLE+'-source.zip': zip_bytes({NAME+'/'+n: b for n, b in public.items()}),
    }
    folder = target/TITLE
    if folder.is_symlink():
        raise ValueError(f'Refusing a linked directory at {folder}')
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in binary.items():
        put(folder/name, data)
    for name, data in archives.items():
        put(target/name, data)
    put(target/'SHA256SUMS.txt', checksum_file(archives))
    put(target/'VERIFICATION.md', public['VERIFICATION.md'])
    # Keep local chart links in the standalone report usable outside the source ZIP.
    charts = target / 'docs'
    if charts.is_symlink():
        raise ValueError(f'Refusing a linked directory at {charts}')
    charts.mkdir(exist_ok=True)
    for name, data in public.items():
        if name.startswith('docs/rc1-') and name.endswith('.png'):
            put(target/name, data)
    put(target/'国际服测试说明.txt', public['国际服测试说明.txt'])
    print(checksum_file(archives).decode(), end='')


if __name__ == '__main__':
    main()
