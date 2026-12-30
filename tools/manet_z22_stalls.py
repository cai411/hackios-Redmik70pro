"""Find the worst no-write gap inside each held gesture, including its edges."""
from pathlib import Path
from hashlib import sha256
import json, re,sys
from statistics import median
from manet_z20_timing import held_breakdown

DIST=Path(__file__).resolve().parents[1]/'dist'
gestures={'2':'上滑','4':'左滑','6':'右滑','8':'下滑'}

def measure(timing):
    rows=timing['rows']
    results={}
    for phase,label in gestures.items():
        w=timing['phases'][phase]['held']
        start,stop=w['start_us'],w['stop_us']
        written=[r for r in rows if r['fence'] and start<=r['end']<stop]
        updates=[r['end'] for r in written]
        gaps=list(zip([start]+updates,updates+[stop]))
        a,b=max(gaps,key=lambda g:g[1]-g[0])
        totals=held_breakdown(rows,a,b)
        if not totals or b-a!=w['peak_gap_us'] or len(updates)!=w['updates']:
            raise ValueError('cannot account for '+label)
        elapsed=stop-start
        if elapsed<=0 or sum(totals.values())!=b-a:
            raise ValueError('invalid timeline')
        complete=[r for r in rows if a<r['end']<=b and r['end']<stop]
        subsequent=written[1:]
        first=updates[0]-start if written else None
        rate=(len(updates)-1)*1e6/(updates[-1]-updates[0]) if subsequent else None
        def typical(k):return median(r[k] for r in subsequent) if subsequent else None
        results[phase]=dict(rate=w['rate'],elapsed=elapsed,updates=len(updates),
            first=first,steady=rate,render_median=typical('render'),after_median=typical('after'),
            late=sum(60*r['render']>1000000 for r in subsequent),
            stalls50=sum(y-x>50000 for x,y in gaps),peak=b-a,
            held_start=a-start,held_end=b-start,
            duplicates=sum(not r['fence'] for r in complete),parts=totals,
            edge='按下后' if a==start else '松开前' if b==stop else '拖动中')
    return results

def report(version):
    if not re.fullmatch('z22[a-z]|z23|z24[dp]?',version):raise ValueError('version')
    data=json.loads((DIST/f'desktop-{version}-review.json').read_text(encoding='utf8'))
    result=['# 按住手势期间的停顿','',
            '按输入事件时间裁剪每个区间。仅计入完成信号和内容核对通过的 GPU 写入。首尾边界包括从按下到首次写入，以及最后一次写入到松开。重复提交不会截断空档。时间单位为毫秒。','',
            '表中最后三列只分解每次手势最长的一个空档。绘制阶段可能包含同步等待和线程抢占。提交后包含显示驱动和回读。时间戳按微秒取整，列和可能略有差异。没有物理扫描时间戳。','']
    measured={}
    for key,d in data.items():
        if not d.get('all_logged') or d.get('bad') or d.get('invalid') or d.get('failures'):
            raise ValueError('unverified '+key)
        name=d['source']
        interval='301' if key in ('z24d','z24p') else '351[a-c]?'
        if not re.fullmatch('xnu-var53c37'+re.escape(key)+'-auto-startup-ram2c-container-t'+interval+'[.]log',name):
            raise ValueError('source')
        if sha256((DIST/name).read_bytes()).hexdigest()!=d['sha256']:
            raise ValueError('source changed')
        if 'diagnostic' in d:
            if d['diagnostic']['verified'] or d['timing'].get('reason')!='final fence or surface':
                raise ValueError('unrecognized diagnostic')
            result += [f"**{key} 仅供卡顿诊断。** 缺少末次完成和安全退出回执。表中结果仅按逐帧记录统计，完整校验未通过。",'']
        measured[key]=measure(d.get('diagnostic',d['timing']))
    for phase,label in gestures.items():
        result+=['## '+label,'',
                 '| 版本 | 每秒有效写入 | 超过 50 毫秒次数 | 最长空档 | 所在阶段 | 按下后起止时间 | 空档内重复提交 | 绘制前 | 绘制到提交 | 提交后 |',
                 '|---|---:|---:|---:|---|---:|---:|---:|---:|---:|']
        for key,phases in measured.items():
            m=phases[phase]
            result.append(f"| [{key}]({data[key]['source']}) | {m['rate']:.2f} | {m['stalls50']} | {m['peak']/1000:.2f} | {m['edge']} | "
                f"{m['held_start']/1000:.2f}–{m['held_end']/1000:.2f} | {m['duplicates']} | "+
                ' | '.join(f"{m['parts'][k]/1000:.2f}" for k in ('idle','render','after'))+' |')
        result.append('')
        result+=['以下将首次写入前的空档与后续更新分开。首末写入之间的速率不含两端空档，不能替代上表的完整按住窗口。后续绘制时间只计相邻完成之间未重叠的绘制段，超过 16.67 毫秒表示该段已超过一个 60 Hz 周期。','',
                 '| 版本 | 按下到首次写入 | 首末写入之间每秒更新 | 后续绘制中位数 | 后续提交到完成中位数 | 仅绘制就超时的次数 / 后续写入 |',
                 '|---|---:|---:|---:|---:|---:|']
        def fmt(val,scale=1000):return '—' if val is None else f'{val/scale:.2f}'
        for key,phases in measured.items():
            m=phases[phase]
            result.append(f"| {key} | {fmt(m['first'])} | {fmt(m['steady'],1)} | {fmt(m['render_median'])} | "
                          f"{fmt(m['after_median'])} | {m['late']} / {max(0,m['updates']-1)} |")
        result.append('')
    (DIST/f'desktop-{version}-stalls.md').write_text('\n'.join(result),encoding='utf8')
    for key,phases in measured.items():
        for label,m in phases.items():
            print(key,label,round(m['rate'],2),m['stalls50'],m['peak'],m['duplicates'],list(m['parts'].values()))

if __name__=='__main__':
    report(sys.argv[1])
