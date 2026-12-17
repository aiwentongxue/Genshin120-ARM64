#!/usr/bin/env python3
"""Recompute measured display cadence from Metal windows. No frame-level estimates."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
from statistics import median

REPORT = Path(__file__).resolve().parents[1] / 'local-measurements'
ZONE = timezone(timedelta(hours=8))
LAYER = 'WineMetalLayer: WineMetalView'


def valid_window(row):
    """Only accept one named Wine layer with complete timing and dimensions."""
    if row.get('layer') != LAYER or row.get('layers') != 1:
        return False
    return all(isinstance(row.get(key), (int, float)) and math.isfinite(row[key]) and row[key] > 0
               for key in ('ts', 'width', 'height', 'frames', 'mean_ms'))


def convert(ndjson, dest):
    columns = ['time', 'region', 'pid', 'layer', 'layers', 'width', 'height', 'active', 'frames', 'mean_ms', 'window_fps']
    with ndjson.open(encoding='utf-8') as raw, dest.open('x', newline='', encoding='utf-8-sig') as f:
        out = csv.DictWriter(f, fieldnames=columns, extrasaction='ignore')
        out.writeheader()
        for line in raw:
            row = json.loads(line)
            if not valid_window(row):
                continue
            # v1.1 captures were CN-only and did not contain a region field.
            row.setdefault('region', 'cn')
            if row['region'] not in ('cn', 'global'):
                raise ValueError('Unknown region')
            row['time'] = datetime.fromtimestamp(row['ts'], ZONE).isoformat(timespec='microseconds')
            out.writerow(row)


def read(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def select(samples, interval):
    begin, end = (datetime.fromisoformat(interval[key]) for key in ('begin', 'end'))
    rows = [r for r in samples if r['layer'] == LAYER and r['layers'] == '1'
            and all(r[k] == interval[k] for k in ('pid', 'width', 'height'))
            and begin <= datetime.fromisoformat(r['time']) < end]
    if not rows or len({r['time'] for r in rows}) != len(rows):
        raise ValueError('Empty or duplicated windows in ' + interval['label'])
    regions = {r.get('region', 'cn') for r in rows}
    if len(regions) != 1 or not regions <= {'cn', 'global'}:
        raise ValueError('Unknown or mixed PC editions in ' + interval['label'])
    return rows


def stats(rows):
    frames = sum(int(r['frames']) for r in rows)
    seconds = sum(int(r['frames']) * float(r['mean_ms']) / 1000 for r in rows)
    fps = [1000 / float(r['mean_ms']) for r in rows]
    return dict(windows=len(rows), count=frames, seconds=round(seconds, 2),
                weighted=round(frames/seconds, 2), median=round(median(fps), 2),
                low=round(min(fps), 2), high=round(max(fps), 2),
                above60=sum(x > 60.5 for x in fps), near120=sum(119.5 <= x < 120.5 for x in fps))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--convert', type=Path, help='input from measure.py')
    p.add_argument('--report', type=Path, default=REPORT)
    args = p.parse_args()
    path = args.report / 'Metal窗口采样.csv'
    intervals = args.report / '统计区间.csv'
    if args.convert:
        args.report.mkdir(parents=True, exist_ok=True)
        convert(args.convert, path)
        if not intervals.is_file():
            print(f'Converted {path}. Add {intervals} to summarize intervals.')
            return
    if not (path.is_file() and intervals.is_file()):
        p.error('Supply your own local measurements using --report. See docs/measurements.md.')
    samples = read(path)
    for interval in read(intervals):
        print(interval['label'], json.dumps(stats(select(samples, interval)), ensure_ascii=False))


if __name__ == '__main__':
    main()
