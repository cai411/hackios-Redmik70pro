"""Standalone, comparable timing plots for held gestures with verified retirement."""
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ('z61', 'z64')
GESTURES = {8: '下滑', 4: '左滑', 6: '右滑', 2: '上滑'}


def samples(data, phase):
    timing = data['timing']
    if (data['errors'] or not timing.get('rows') or not data.get('all_logged')
            or not data['retained']['contiguous'] or data['retained']['unconfirmed']):
        raise ValueError('Incomplete capture, do not chart it as a valid comparison')
    phases = timing['phases']
    p = phases.get(str(phase)) or phases[phase]
    h = p['held']
    start, end = h['start_us'], h['stop_us']
    rows = [row for row in timing['rows'] if start <= row['end'] < end and row['fence']]
    points = [start] + [r['end'] for r in rows] + [end]
    gaps = [b - a for a, b in zip(points, points[1:])]
    if (not rows or len(rows) != h['updates'] or max(gaps) != h['peak_gap_us']
            or sum(gaps) != h['elapsed_us'] or min(gaps) < 0
            or not h['breakdown_us'] or not p.get('next_update_us')):
        raise ValueError('Failed window checks')
    return h, rows, gaps, p['next_update_us']


def chart(data, versions=VERSIONS):
    if versions not in (VERSIONS, ('z61','z64','z65'), ('z61','z65','z67')):
        raise ValueError('unknown comparison')
    html = ['''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>manet · 桌面滑动实测</title>
<style>
body{background:#f2f5f7;color:#172737;font:16px/1.6 system-ui,sans-serif;margin:4vh auto;padding:0 18px;max-width:980px;font-variant-numeric:tabular-nums}
h1{font-size:clamp(25px,4vw,36px);letter-spacing:-.04em;margin:6px 0}p{margin:6px 0 14px;color:#43586a}
small{color:#12696c;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:right;padding:6px;border-bottom:1px solid #dae3e7}th:first-child,td:first-child{text-align:left}
details{padding:15px 20px;border:1px solid #d7dfe4;border-radius:12px;margin:12px 0;background:white}
summary{font-weight:650;cursor:pointer;font-size:18px}summary span{float:right;color:#12696c;font-size:15px}
svg{display:block;width:100%;margin-top:9px}svg text{font:14px system-ui;fill:#455e70}
rect:hover{fill:#422d97}.scroll{overflow:auto}a{color:#12696c}b{color:#a44221}
@media(max-width:540px){summary span{float:none;display:block}table{min-width:630px}details{padding:12px}svg{min-width:580px}}
</style><main>
<small>MANET　/　ADRENO 750　/　RAM2c</small>
<h1>连续滑动时，画面多久更新一次？</h1>
<p>两版各一次实机记录。只统计按住期间驱动确认的新写入，重复提交不计。没有面板扫描时间戳，更新率不能代表屏幕实际帧率。</p>
<p>展开手势可比较每段等待时间。虚线对应 16.67 ms，<b>橙色</b>标出超过 33.33 ms 的间隔。最左、最右的间隔包含按下和松开边界。将指针移到柱子上可看时间。</p>''']
    for p, name in GESTURES.items():
        selected = {v: samples(data[v], p) for v in versions}
        maximum = max(50000, max(max(a[2]) for a in selected.values()))
        rates = [f'{v}　{selected[v][0]["rate"]:.2f}' for v in versions]
        html.append('<details'+(' open' if p == 8 else '')+'><summary>'+name+
                    '<span>'+'　/　'.join(rates)+' 次/秒</span></summary><div class="scroll"><table><tr>'
                    '<th>版本</th><th>按住 ms</th><th>更新</th><th>首次响应 ms</th><th>最长间隔 ms</th>'
                    '<th>绘制中位 ms</th><th>超过 33.33 ms</th></tr>')
        for v, (h, rows, gaps, first) in selected.items():
            values = [v, f'{h["elapsed_us"]/1000:.1f}', len(rows), f'{first/1000:.2f}',
                      f'{max(gaps)/1000:.2f}', f'{median(r["render"] for r in rows)/1000:.2f}',
                      sum(g * 30 > 1000000 for g in gaps)]
            html.append('<tr>'+''.join(f'<td>{val}</td>' for val in values)+'</tr>')
        html.append(f'</table><svg viewBox="0 0 910 {len(versions)*156}" role="img" aria-label="'+name+'确认更新间隔，单位毫秒">')
        for i, (v, (h, rows, gaps, first)) in enumerate(selected.items()):
            base = 127 + 156*i
            html.append(f'<text x="4" y="{base-88}">{v}</text>')
            step = 810/len(gaps)
            for j, gap in enumerate(gaps):
                height = 100*gap/maximum
                color = '#c45124' if gap*30 > 1000000 else {'z61':'#68859b','z64':'#0c8680','z65':'#4168ba','z67':'#0c8680'}[v]
                label = '松开' if j == len(rows) else '写入 '+str(rows[j]['frame'])
                html.append(f'<rect x="{79+j*step:.2f}" y="{base-height:.2f}" width="{step*.86:.2f}" '
                            f'height="{height:.2f}" fill="{color}"><title>{label}　{gap/1000:.2f} ms</title></rect>')
            for val in [0, 1e6/60, maximum]:
                y = base - 100*val/maximum
                html.append(f'<path d="M74 {y} H890" stroke="#64788b" stroke-dasharray="4 4"/>'
                            f'<text x="68" y="{y+4}" text-anchor="end">{val/1000:.2f}</text>')
        html.append('</svg></div></details>')
    html.append('<p>首次响应从事件发出算到事件投递结束后开始绘制的首次确认更新。绘制中位数包含同步等待。各图横轴按更新顺序排列，同一手势使用相同纵轴。</p>'
                '<a href="z64-comparison.json">查看原始统计</a></main></html>')
    return '\n'.join(html).replace('两版各一次','每个版本各一次').replace('z64-comparison.json', versions[-1]+'-comparison.json')


if __name__ == '__main__':
    versions = {():VERSIONS, ('z65',):VERSIONS+('z65',), ('z67',):('z61','z65','z67')}[tuple(sys.argv[1:])]
    source = ROOT / 'dist' / (versions[-1]+'-comparison.json')
    result = chart(json.loads(source.read_text(encoding='utf8')),versions)
    source.with_suffix('.html').write_text(result, encoding='utf8')
