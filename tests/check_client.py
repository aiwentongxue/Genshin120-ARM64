#!/usr/bin/env python3
"""Independent, offline reference check for both PC editions. No process access."""
import hashlib
import json
import mmap
from pathlib import Path
import re
import struct
import sys


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


EDITIONS = {
    'yuanshen.exe': ('CN', 'YuanShen_Data', '原神'),
    'genshinimpact.exe': ('Global', 'GenshinImpact_Data', 'Genshin Impact'),
}


def unique_fields(items):
    fields = {}
    for k, v in items:
        if k in fields and k in ('remoteName', 'md5', 'fileSize'):
            raise ValueError('Duplicate manifest field')
        fields[k] = v
    return fields


def verify(path):
    name = path.name.lower()
    require(name in EDITIONS, 'Expected YuanShen.exe or GenshinImpact.exe')
    tag, directory, product = EDITIONS[name]
    data = path.parent / directory
    app = data / 'app.info'
    require((data/'globalgamemanagers').is_file() and app.is_file() and app.stat().st_size <= 4096 and
            app.read_bytes().decode('utf-8-sig').rstrip('\r\n') in ('miHoYo\n'+product, 'miHoYo\r\n'+product),
            f'Missing {tag} player metadata')
    manifest = path.parent / 'pkg_version'
    require(manifest.stat().st_size <= 64*1024*1024, 'Excessive manifest size')
    with manifest.open(encoding='utf-8-sig') as lines:
        records = [json.loads(line, object_pairs_hook=unique_fields) for line in lines if name in line.lower()]
    records = [row for row in records if isinstance(row, dict) and isinstance(row.get('remoteName'), str)
               and row['remoteName'].lower() == name]
    require(len(records) == 1 and type(records[0]['fileSize']) is int and
            4096 <= records[0]['fileSize'] == path.stat().st_size <= 0xffffffff,
            'Missing, duplicated or stale installation record')
    require(isinstance(records[0]['md5'], str), 'Invalid manifest digest')
    with path.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as b:
        require(hashlib.md5(b).hexdigest() == records[0]['md5'].lower(), 'Manifest mismatch')
        h = struct.unpack_from('<I', b, 60)[0]
        sig, machine, count = struct.unpack_from('<4sHH', b, h)
        require(b[:2] == b'MZ' and sig == b'PE\0\0' and machine == 0x8664 and 2 <= count <= 96,
                'Not an x64 PE')
        opt, flags, magic = struct.unpack_from('<HHH', b, h+20)
        require(opt >= 112 and flags & 0x2002 == 2 and magic == 0x20b and
                struct.unpack_from('<H', b, h+92)[0] == 2, 'Expected PE32+ GUI')
        span, headers = struct.unpack_from('<II', b, h+80)
        require(h+24+opt+40*count <= headers <= min(span, len(b)), 'Invalid header size')
        sections = {}
        for i in range(count):
            record = struct.unpack_from('<8sIIII12xI', b, h + 24 + opt + 40*i)
            name = record[0].rstrip(b'\0')
            if name not in (b'.text', b'.data'):
                continue
            length, va, raw, pos, flags = record[1:]
            require(name not in sections and headers <= pos and pos+raw <= len(b) and
                    headers <= va and va+max(raw, length) <= span, 'Invalid section extent')
            sections[name] = (min(length, raw), va, pos, flags)
        length, va, pos, flags = sections[b'.text']
        require(flags & 0xe0000020 == 0x60000020, 'Invalid code section')
        size, data_va, raw, flags = sections[b'.data']
        require(flags & 0xe0000060 == 0xc0000040, 'Not ordinary initialized writable data')
        targets = set()
        counts = []
        for pattern, step in [(rb'\x8b\x0d....\xeb.\x33\xc0', 6),
                              (rb'\x66\x0f\x6e\x0d....\x0f\x57\xc0\x0f\x5b\xc9', 8)]:
            hits = 0
            for hit in re.compile(b'(?='+pattern+b')', re.S).finditer(b, pos, pos+length):
                rel = struct.unpack_from('<i', b, hit.start()+step-4)[0]
                target = va + hit.start()-pos + step + rel
                require(target % 4 == 0 and 0 <= target-data_va <= size-4, 'Invalid data field')
                require(struct.unpack_from('<i', b, raw+target-data_va)[0] == -1, 'Unexpected initial value')
                hits += 1
                targets.add(target)
            counts.append(hits)
        require(len(targets) == 1, 'No unique field')
        print(f'PASS {tag} x64 local package, references {counts}, unique aligned initialized field')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit("usage: check_client.py /path/to/{YuanShen.exe|GenshinImpact.exe}")
    try:
        verify(Path(sys.argv[1]))
    except (OSError, KeyError, ValueError, struct.error) as exc:
        sys.exit(str(exc))
