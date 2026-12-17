#!/usr/bin/env python3
"""Read only the active PC game's named Metal windows. No configuration changes."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import select
import subprocess as sp
import time
from summarize import valid_window

CLIENTS = {'cn':'YuanShen.exe', 'global':'GenshinImpact.exe'}


def identity(pid, region=None):
    info = sp.run(['ps','-p',pid,'-o','lstart=,comm='], text=True, capture_output=True)
    line = info.stdout.strip()
    for edition, exe in CLIENTS.items():
        if region and edition != region:
            continue
        if re.search(r'[/\\]'+re.escape(exe)+r'$', line, re.I):
            return line, edition
    return None


def confirm_renderer(pid, expected=None):
    launch = identity(pid, expected)
    if not launch or int(pid) <= 1:
        raise SystemExit('Expected the macOS renderer PID for the selected PC client')
    region = launch[1]
    files = sp.run(['lsof','-nP','-p',pid,'-Fn'],capture_output=True,text=True).stdout
    if not re.search(r'(?im)^n.*/'+re.escape(CLIENTS[region])+r'$',files):
        raise SystemExit('PID is not holding the corresponding PC client file')
    return launch


def collect(args):
    pid = str(args.pid)
    launch = confirm_renderer(pid, args.region)
    region = launch[1]
    print(f'Confirmed {region}: {CLIENTS[region]}', flush=True)
    start = time.monotonic()
    decoder = json.JSONDecoder()
    partial = ''
    samples = 0
    with args.output.open('x',encoding='utf-8') as out:
        child = sp.Popen(['/usr/bin/metalperftrace','listen','--json','--pid',pid,'--interval','1'],
                         stdout=sp.PIPE)
        try:
            while child.poll() is None and time.monotonic() - start < args.seconds and identity(pid,region) == launch:
                if not select.select([child.stdout],[],[],1)[0]: continue
                block = os.read(child.stdout.fileno(),65536)
                if not block: break
                partial += block.decode('utf-8',errors='replace')
                while partial.strip():
                    partial = partial.lstrip()
                    if not partial.startswith('{'):
                        pos = partial.find('{')
                        if pos == -1: partial=''; break
                        partial = partial[pos:]
                    try:
                        obj, end = decoder.raw_decode(partial)
                    except ValueError:
                        if len(partial)>4000000: raise RuntimeError('Invalid metalperftrace data')
                        break
                    partial = partial[end:]
                    if str(obj.get('PID','')) != pid: continue
                    layers = obj.get('Layers', [])
                    if len(layers) != 1: continue
                    layer = layers[0]
                    config = layer.get('Configuration',{})
                    stats = layer.get('Performance Stats',{})
                    timing = stats.get('Frame-On-Glass Interval Stats',{})
                    row = dict(region=region, pid=args.pid, ts=obj.get('Timestamp'),
                               observed=time.time(), layers=1, layer=config.get('Name'),
                               width=config.get('Width (pixels)'), height=config.get('Height (pixels)'),
                               active=stats.get('Time Active (sec)'), frames=timing.get('Count'),
                               mean_ms=timing.get('Average (ms)'))
                    if not valid_window(row): continue
                    row['window_fps'] = 1000/row['mean_ms']
                    samples+=1
                    print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
                    if samples<4 or samples % 10==0:
                        print(datetime.datetime.now().strftime('%H:%M:%S'),samples, row['layer'],
                              row['width'],row['height'],round(row['window_fps'],2),flush=True)
        finally:
            if child.poll() is None: child.terminate()
            try:child.wait(timeout=5)
            except sp.TimeoutExpired:
                child.kill();child.wait()
    print('Window samples:',samples)
    if not samples: raise SystemExit('No complete named Metal layer. Start capture when launching the game.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('pid', type=int, help='macOS pid of the Windows renderer')
    parser.add_argument('output', type=Path)
    parser.add_argument('--seconds', type=int, default=120)
    parser.add_argument('--region', choices=('cn', 'global'), help='require a specific edition')
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error('--seconds must be positive')
    collect(args)
