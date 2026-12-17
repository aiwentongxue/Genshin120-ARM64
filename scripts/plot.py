#!/usr/bin/env python3
"""Plot selected open-world, post-teleport and display-change intervals."""
import argparse
from datetime import datetime
from pathlib import Path
import subprocess
from summarize import REPORT, read, select, stats


def interval_name(scene, period):
    action = '切换' if scene in ('窗口模式','内建屏') else '加载'
    return f'{scene}{action}后 10–{10+period} 秒'


def render(report, scene, period, suffix):
    marks = read(report/'统计区间.csv')
    interval = next(m for m in marks if m['label'] == interval_name(scene, period))
    origin = datetime.fromisoformat(interval['begin'])
    rows = select(read(report/'Metal窗口采样.csv'), interval)
    values = stats(rows)
    edition = '原神国际服' if rows[0].get('region') == 'global' else '原神国服'
    ink, muted, teal, amber, grid = '#14283c', '#486073', '#00786d', '#a35009', '#dce5e9'
    phase = '切换' if scene in ('窗口模式','内建屏') else '加载'
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="2160" height="1040" viewBox="0 0 1080 520">',
             f'<title>{edition}{scene}{phase}后 10 至 {10+period} 秒的 Metal 实测窗口</title>',
             '<rect width="1080" height="520" fill="#ffffff"/>',
             '<g font-family="PingFang SC, Microsoft YaHei, sans-serif">']
    def text(x, y, s, size=15, color=muted, weight=400, anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
                     f'font-weight="{weight}" fill="{color}">{s}</text>')
    def line(x1, y1, x2, y2, color=grid, width=1, dash=''):
        pattern=f' stroke-dasharray="{dash}"' if dash else ''
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                     f'stroke="{color}" stroke-width="{width}"{pattern}/>')
    x_at = lambda delta: 79 + 943*delta/period
    y_at = lambda fps: 397 - (fps-30)*2.68
    text(42,47,f'{edition}  ·  {scene}实际显示帧率',27,ink,600)
    text(42,80,f'Metal    /    {int(interval["width"])} × {int(interval["height"])}',16)
    text(1032,49,f'{values["weighted"]:.2f} FPS',31,teal,600,'end')
    text(1032,80,'有效窗口加权平均',15,muted,400,'end')
    line(42,103,1038,103)
    for tick in (30,60,90,120):
        y = y_at(tick)
        color = amber if tick == 120 else muted
        text(64,y+5,str(tick),14,color,500,'end')
        if tick==120:
            line(79,y,1022,y,amber,1.6,'6 5')
            text(1022,y-12,'120 FPS 上限',14,amber,500,'end')
        else:
            line(79,y,1022,y)
    for sec in range(0,period+1,period//6):
        x=x_at(sec)
        text(x,424,str(sec),14,muted,400,'middle')
        line(x,397,x,404)
    text(550,453,'观测时间（秒）',15,muted,400,'middle')
    text(64,133,'FPS',13,muted,500,'end')
    for row in rows:
        delta = (datetime.fromisoformat(row['time'])-origin).total_seconds()
        fps = 1000/float(row['mean_ms'])
        parts.append(f'<circle cx="{x_at(delta):.2f}" cy="{y_at(fps):.2f}" r="3.9" fill="{teal}"/>')
    line(42,468,1038,468)
    text(42,497,f'{phase}完成 10 秒后开始观测。每个点代表一个有效窗口，共 {len(rows)} 个，缺测处留空。',15)
    text(1038,497,f'约 120 FPS 的窗口有 {values["near120"]} 个',15,teal,500,'end')
    parts.append('</g></svg>')
    svg=report/f'实际帧率{suffix}.svg'
    svg.write_text('\n'.join(parts)+'\n',encoding='utf-8')
    subprocess.run(['/usr/bin/sips','-s','format','png',svg,'--out',svg.with_suffix('.png')],check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--report',type=Path,default=REPORT)
    folder=p.parse_args().report
    if not all((folder / name).is_file() for name in ('统计区间.csv', 'Metal窗口采样.csv')):
        p.error('Supply your own local measurements using --report. See docs/measurements.md.')
    marks = {m['label'] for m in read(folder/'统计区间.csv')}
    charts = [('大世界', 120, ''), ('第二场景', 60, '-切换后'),
              ('窗口模式', 120, '-窗口模式'), ('内建屏', 120, '-内建屏')]
    valid = [item for item in charts if interval_name(item[0],item[1]) in marks]
    if not valid:
        p.error('No chart interval labels found. See docs/measurements.md.')
    for chart in valid:
        render(folder, *chart)
