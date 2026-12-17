#!/usr/bin/env python3
"""Compare selected PC edition settings locally. No raw registry output."""
import argparse
import hashlib
import json
from pathlib import Path
import re


CLIENTS = {'cn': 'YuanShen', 'global': 'GenshinImpact'}
SECTIONS = {'cn': {('mihoyo', '原神')},
            'global': {('mihoyo', 'genshin impact'), ('cognosphere', 'genshin impact')}}


def normalized(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def game_section(text, region):
    # Separate the Wine registry paths before decoding escaped UTF-16 key names.
    sections = []
    for section in re.split(r'(?m)^\[', text)[1:]:
        header, _, body = section.partition('\n')
        parts = header.partition(']')[0].split('\\\\')
        if len(parts) != 3 or parts[0].lower() != 'software':
            continue
        key = tuple(re.sub(r'\\x([0-9a-fA-F]{4})', lambda m: chr(int(m[1],16)), part).casefold()
                    for part in parts[1:])
        if key in SECTIONS[region]:
            sections.append(body)
    return sections[0] if len(sections) == 1 else ''


def graphics(text):
    raw = re.search(r'^"GENERAL_DATA_h2389025596"=hex:([0-9a-fA-F,\\ \r\n]+)', text, re.M)
    if not raw:
        return {'graphics': 'unavailable'}
    try:
        settings = json.loads(bytes.fromhex(re.sub('[^a-fA-F0-9]', '', raw[1])).rstrip(b'\0'))
        hashes = {key: normalized(settings[key]) for key in ('graphicsData', 'globalPerfData')}
        grades = json.loads(settings['graphicsData'])['customVolatileGrades']
        items = json.loads(settings['globalPerfData'])['saveItems']
        hashes['quality_table'] = normalized(sorted((e['key'], e['value']) for e in grades))
        hashes['perf_table'] = normalized(sorted((e['entryType'], e['index']) for e in items))
        return hashes
    except (TypeError, ValueError, KeyError):
        return {'graphics': 'unavailable'}


def snapshot(bottle, game, region=None):
    found = [key for key, name in CLIENTS.items() if (game/(name+'.exe')).is_file()]
    if not region and len(found) == 1:
        region = found[0]
    if region not in found:
        raise ValueError('Provide the correct client directory and --region cn or --region global')
    stem = CLIENTS[region]
    text = game_section((bottle / 'user.reg').read_text(errors='replace'), region)
    hashes = {'region': region, **graphics(text)}
    screen = sorted(re.findall(r'^"Screenmanager [^\n]+', text, re.M))
    hashes['Screenmanager'] = normalized(screen) if screen else 'unavailable'
    hashes['cxbottle.conf'] = digest(bottle / 'cxbottle.conf')
    for prefix, base, files in [
        ('游戏', game, [stem+'.exe', 'config.ini', 'pkg_version', 'hoyofps_config.ini',
                      stem+'_Data/boot.config', stem+'_Data/app.info']),
        ('C', bottle / 'drive_c', ['原神120帧解锁器-ARM64.exe', stem+'.exe',
                                   'Genshin120-Global-ARM64.exe', 'Unlocker_292_p3.exe',
                                   'UnlockFPS-ARM64.exe', '原神解锁帧率ARM64.exe',
                                   'hoyofps_config.ini', 'FPS-ARM64.log'])]:
        for name in files:
            path = base / name
            if path.is_file():
                hashes[prefix + '/' + name] = digest(path)
    return hashes


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('bottle', type=Path)
    parser.add_argument('game', type=Path)
    parser.add_argument('--region', choices=tuple(CLIENTS))
    args = parser.parse_args()
    try:
        print(json.dumps(snapshot(args.bottle, args.game, args.region), indent=2, ensure_ascii=False))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
