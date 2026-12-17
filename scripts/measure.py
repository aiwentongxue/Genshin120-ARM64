#!/usr/bin/env python3
"""Read only the active PC game's named Metal windows. No configuration changes."""
import argparse
import datetime
import json
import math
import os
from pathlib import Path
import re
import select
import subprocess as sp
import time

parser = argparse.ArgumentParser()
parser.add_argument('pid', type=int, help='macOS pid of the Windows renderer')
parser.add_argument('output', type=Path)
parser.add_argument('--seconds', type=int, default=120)
args = parser.parse_args()
pid = str(args.pid)


def identity():
    info = sp.run(['ps','-p',pid,'-o','lstart=,comm='], text=True, capture_output=True)
    line = info.stdout.strip()
    if not re.search(r'[/\\]YuanShen\.exe$', line, re.I):
        return ''
    return line


def collect():
    launch = identity()
    if not launch or args.pid <= 1: raise SystemExit('Expected a Windows YuanShen.exe host PID')
    files = sp.run(['lsof','-nP','-p',pid,'-Fn'],capture_output=True,text=True).stdout
    if not re.search(r'(?im)^n.*/YuanShen\.exe$',files):
        raise SystemExit('PID is not holding the PC client file')
    start = time.monotonic()
    decoder = json.JSONDecoder()
    partial = ''
    samples = 0
    with args.output.open('x',encoding='utf-8') as out:
        child = sp.Popen(['/usr/bin/metalperftrace','listen','--json','--pid',pid,'--interval','1'],
                         stdout=sp.PIPE)
        try:
            while child.poll() is None and time.monotonic() - start < args.seconds and identity() == launch:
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
                    rows = []
                    for layer in obj.get('Layers',[]):
                        config = layer.get('Configuration',{})
                        stats = layer.get('Performance Stats',{})
                        timing = stats.get('Frame-On-Glass Interval Stats',{})
                        avg = timing.get('Average (ms)',0)
                        count = timing.get('Count',0)
                        if not avg or not count or not math.isfinite(avg) or avg<=0 or count<=0: continue
                        rows.append(dict(pid=args.pid,ts=obj.get('Timestamp'),observed=time.time(),
                            layer=config.get('Name',''),width=config.get('Width (pixels)'),
                            height=config.get('Height (pixels)'),active=stats.get('Time Active (sec)'),
                            frames=count,mean_ms=avg,window_fps=1000/avg))
                    if not rows: continue
                    row=max(rows,key=lambda r:r['frames'])
                    row['layers']=len(rows)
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
    if not samples: raise SystemExit('No confirmed Metal window stats')


if __name__ == '__main__':collect()
