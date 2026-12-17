#!/usr/bin/env python3
"""Exercise the offline checker against two synthetic file trees. Never run a PE."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLIENTS = [('YuanShen', '原神', 'CN'), ('GenshinImpact', 'Genshin Impact', 'Global')]


def test(base, binary, unrelated, edition, other):
    name, product, tag = edition
    directory = base / ('测试 客户端 ' + tag)
    data = directory / (name+'_Data')
    data.mkdir(parents=True)
    (data / 'globalgamemanagers').write_bytes(b'test')
    client = directory / (name + '.exe')
    info = data / 'app.info'
    manifest = directory / 'pkg_version'

    def check(case, msg, valid=False):
        result = sp.run([sys.executable, ROOT/'tests/check_client.py', client],
                        text=True, capture_output=True, check=False)
        if (result.returncode == 0) != valid or msg not in result.stdout+result.stderr:
            raise ValueError(case + ': ' + result.stdout + result.stderr)
        print('PASS', tag, case)

    def record(blob):
        client.write_bytes(blob)
        return json.dumps(dict(remoteName=client.name, fileSize=len(blob),
                               md5=hashlib.md5(blob).hexdigest())) + '\n'

    good = record(binary)
    manifest.write_text(good)
    info.write_text('miHoYo\n'+product)
    check('Unicode path and metadata', 'PASS '+tag, True)
    info.write_text('miHoYo\n'+other[1])
    check('other edition metadata', 'Missing '+tag)
    info.write_text('\ufeffmiHoYo\r\n'+product+'\r\n')
    check('BOM and CRLF', 'PASS '+tag, True)
    for case, name_in_manifest in [('other edition', other[0]+'.exe'), ('backup', client.name+'.bak'),
                                   ('nested path', 'logs/'+client.name)]:
        manifest.write_text(good.replace(client.name, name_in_manifest))
        check(case, 'Missing, duplicated or stale')
    manifest.write_text(good + good.replace(client.name, client.name.upper()))
    check('duplicate records', 'Missing, duplicated or stale')
    manifest.write_text('{"fileSize":123,'+good[1:])
    check('duplicate field', 'Duplicate manifest field')
    manifest.write_text(good)
    client.write_bytes(binary[:-1]+bytes([binary[-1]^1]))
    check('one-byte mismatch', 'Manifest mismatch')
    client.write_bytes(binary+b'!')
    check('size mismatch', 'Missing, duplicated or stale')
    manifest.write_text(record(unrelated))
    check('unrelated x64 application', 'No unique field')


if __name__ == '__main__':
    tools = Path(sp.check_output(['bash', ROOT/'scripts/toolchain.sh'], text=True).strip())/'bin'
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        def sample(flags):
            output = base / 'dummy.exe'
            sp.run([tools/'x86_64-w64-mingw32-clang++', '-std=c++17', '-mwindows', '-static',
                    '-O2', '-Wall', '-Wextra', '-Werror', '-Wl,--no-insert-timestamp',
                    *flags, ROOT/'tests/fixture.cpp', '-o', output], check=True)
            return output.read_bytes()
        binary, unrelated = sample(['-DSAMPLE_LAYOUT']), sample([])
        for index, entry in enumerate(CLIENTS):
            test(base, binary, unrelated, entry, CLIENTS[1-index])
