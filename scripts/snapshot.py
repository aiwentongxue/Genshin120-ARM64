#!/usr/bin/env python3
"""Record setting digests, not account data. Read-only, for local CN testing."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def normalized(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def snapshot(bottle, game):
    text = (bottle / 'user.reg').read_text(errors='replace')
    raw = re.search(r'^"GENERAL_DATA_h2389025596"=hex:([0-9a-fA-F,\\ \r\n]+)', text, re.M)
    if not raw:
        raise ValueError('CN graphics settings not found')
    settings = json.loads(bytes.fromhex(re.sub('[^a-fA-F0-9]', '', raw[1])).rstrip(b'\0'))
    hashes = {key: normalized(settings[key]) for key in ('graphicsData', 'globalPerfData')}
    grades = json.loads(settings['graphicsData'])['customVolatileGrades']
    items = json.loads(settings['globalPerfData'])['saveItems']
    hashes['quality_table'] = normalized(sorted((e['key'], e['value']) for e in grades))
    hashes['perf_table'] = normalized(sorted((e['entryType'], e['index']) for e in items))
    screen = sorted(re.findall(r'^"Screenmanager [^\n]+', text, re.M))
    if screen:
        hashes['Screenmanager'] = normalized(screen)
    hashes['cxbottle.conf'] = digest(bottle / 'cxbottle.conf')
    for prefix, base, files in [
        ('游戏', game, ['YuanShen.exe', 'config.ini', 'pkg_version', 'hoyofps_config.ini',
                      'YuanShen_Data/boot.config', 'YuanShen_Data/app.info']),
        ('C', bottle / 'drive_c', ['原神120帧解锁器-ARM64.exe', 'YuanShen.exe',
                                   'Unlocker_292_p3.exe', 'UnlockFPS-ARM64.exe',
                                   '原神解锁帧率ARM64.exe', 'hoyofps_config.ini', 'FPS-ARM64.log'])]:
        for name in files:
            path = base / name
            if path.is_file():
                hashes[prefix + '/' + name] = digest(path)
    return hashes


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('bottle', type=Path)
    parser.add_argument('game', type=Path)
    args = parser.parse_args()
    print(json.dumps(snapshot(args.bottle, args.game), indent=2, ensure_ascii=False))
