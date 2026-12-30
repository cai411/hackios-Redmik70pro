"""Evaluate one z107 capture. Unconfirmed windows stay diagnostic."""
from pathlib import Path
import json,re
from manet_z86_window import check
from manet_z105_audit import analyze as analyze105
from manet_z106_audit import audit as audit106, rawlines, samples, _move_stats
from manet_z106_diagnostic import ROOT, GESTURES, window, load
from manet_z107_audit import audit as audit107

V='z107'
VERSIONS=('z105','z106',V)


def collect(runs):
    d=runs[V]
    status=check(V,d)
    if d['checks78'] or d['checks79'] or d['continuity76']['errors']:
        raise ValueError('invalid sampler or composition record')
    if status['verified']:
        a,t=load(V,runs)
    else:
        a=t=d['confirmed_only']
        if (a['verified'] is not False or d['errors']!=['missing verified gesture timing']
                or a['rows'][0]['frame']!=a['unchecked'] or a['rows'][0]['fence']
                or a['rows'][0]['phase']!=2):
            raise ValueError('unsupported diagnostic window')
    lines=rawlines(ROOT,V)
    m=[tuple(map(int,r.groups())) for line in lines if (r:=re.fullmatch(
        r'manet-z59: move=(\d+) posted=(\d+) read=(\d+) start=(\d+) end=(\d+)',line))]
    timing=_move_stats(t,m,24,a['pan80'])
    diag=dict(d,focus94=a['focus94'],focus95=a['focus95'],layers_z106=d['layers_z107'])
    result=analyze105(ROOT,V,diag)
    result.update(audit106(lines,diag,result['slots']))
    result.update(audit107(lines,result))
    result.update(input=timing,verified=status['verified'],unchecked=a.get('unchecked'),
                  errors=d['errors'],sha256=d['sha256'],rows256=samples(lines))
    phases={p:window(t,p,a['pan80']) for p in GESTURES}
    if phases['8']['median_us']!=timing['large_median_us']:raise ValueError('unmatched writes')
    evidence={k:result[k] for k in ('verified','unchecked','errors','sha256','input')}
    evidence.update(version=V,phases=phases)
    return result,evidence,a


def report(runs,result,evidence,current):
    out=[]
    add=out.append
    views={V:current}
    phases={V:evidence['phases']}
    names={v:v for v in VERSIONS}
    for v in VERSIONS[:-1]:
        a,t=load(v,runs)
        views[v]=a
        phases[v]={p:window(t,p,a['pan80']) for p in GESTURES}
    names['z106']='z106 诊断'
    if not result['verified']:names[V]='z107 诊断'
    add('# z107 桌面实机复核\n')
    d=runs[V]
    q=phases[V]['8']
    if result['verified']:
        add('z107 手势时序通过驱动记录核验。z105 作为正式对照。')
    else:
        add(f"**z107 整轮时序未通过核验。** 上滑首条记录 {result['unchecked']} 缺少驱动确认，仅列出有回执的更新供诊断。")
    add('z106 首条记录 1109 缺失确认，仅作诊断。各版均测试一次。驱动写入可包含局部更新和重复内容，不能当作面板帧率。\n')
    add(f"右上角下拉后，首次大面积更新用时 {q['first_large_us']/1000:.2f} ms。连续间隔中位数为 {q['median_us']/1000:.2f} ms，{q['in_budget']}/{len(q['intervals_us'])} 个间隔在 16.67 ms 内。\n")
    add('## 大面积更新\n')
    add('每次至少写入 100 万像素，按下后至松手前收到回执。下拉只统计首次展示事件结束后开始绘制的更新。时间单位为毫秒。\n')
    add('|手势|版本|次数|首次完成|绘制中位|提交后中位|间隔中位|最长间隔|16.67 ms 内间隔|')
    add('|---|---|---:|---:|---:|---:|---:|---:|---:|')
    for p,name in GESTURES.items():
        for v in VERSIONS:
            w=phases[v][p]
            times=[w['first_large_us'],w['render_median_us'],w['after_median_us'],w['median_us'],max(w['intervals_us'])]
            add(f"|{name}|{names[v]}|{w['large_count']}|"+'|'.join(f'{i/1000:.2f}' for i in times)+f"|{w['in_budget']}/{len(w['intervals_us'])}|")
    mi=result['input']
    add(f"\n本轮下拉发出 {mi['count']} 个移动事件，发出间隔中位数 {mi['post_median_us']/1000:.2f} ms，首次大面积更新前已投递 {mi['before_first_large']} 个。一个事件可能触发多次更新，多个事件也可能合并。\n")
    add('|版本|首次展示事件 ms|连接初始化 ms|玻璃布局 ms|事件后至开画 ms|')
    add('|---|---:|---:|---:|---:|')
    for v,a in sorted(views.items()):
        pan=a['pan80']
        vals=[pan['event']['wall'],a['focus86']['connection']['elapsed'],a['focus86']['glass']['elapsed'],pan['next_begin']-pan['end']]
        add('|'+names[v]+'|'+'|'.join(f'{x/1000:.2f}' for x in vals)+'|')
    add('\n上述计时可能嵌套，不能相加。\n')
    add('## 256 像素宽的采样与复制\n')
    s,p,c=result['sample107'],result['packed107'],result['copy107']
    f=result['copies106']
    add(f"下拉期间每个工作线程每 64 次抽查一次。{s['total']:,} 个样本中，第四参数非零 {s['flagged']:,} 次，步长不符 {s['step']:,} 次，横坐标偏离像素中心 {s['x']:,} 次，纵坐标偏离 {s['y']:,} 次。精确落在像素中心的 {s['center']:,} 次中有 {s['accepted']:,} 次进入直接复制或核验。\n")
    add(f"精确计数显示 CPU 直接复制 {f['copy1']+f['copy2']:,} 行，其中第四参数非零 {c['copied']:,} 行。另有 {f['checks']:,} 次原始绘制对照，错误标志为 {f['bad']}。这部分仍由 CPU 执行。\n")
    add(f"GPU 首槽筛选 {p['tested']:,} 次，其中第四参数非零 {p['flagged']:,} 次。筛选发生在抽样和几何预检之后，与上面的直接复制样本范围不同。步长拒绝 {p['step']:,} 次，横坐标拒绝 {p['x']:,} 次，高度不足 {p['small']:,} 次，纵向采样位置不符 {p['phase']:,} 次，越界 {p['bounds']:,} 次。剩余候选 {p['eligible']:,} 次，三段提交 {result['admission106']['selected']} 次，提交时非零参数标记为 {p['selected_flag']}。另暂缓投影候选 {p['project']:,} 次。\n")
    add('|段|初验及抽查|复用次数|采用像素|源变化拒绝|')
    add('|---|---:|---:|---:|---:|')
    for i,b in enumerate(result['bands106'],1):
        add(f"|{i}|{b['checked']}|{b['used']}|{256*b['used']:,}|{b['stale']}|")
    add('\n|本轮缓存槽|源尺寸|行宽|行匹配|源变化拒绝|核验未通过|CPU 修正行|复用次数|')
    add('|---|---|---:|---:|---:|---:|---:|---:|')
    for i,slot in enumerate(current['focus95']['slots']):
        h=result['slots']['hits']
        a=result['slots']['audits'][i]
        add(f"|{i+1}|{slot['w']}×{slot['h']}|{slot['n']}|{h['hit'+str(i)]}|{a['stale']}|{a['failed']}|{a['patched']}|{h['uses'+str(i)]}|")
    add('\n|版本|所有行宽纹理复用像素|其中无需 CPU 数值修正|蒙版复用像素|')
    add('|---|---:|---:|---:|')
    for v in VERSIONS:
        t=runs[v]['samplers78']['8']
        add(f"|{names[v]}|{t['texture']['px']:,}|{t['texture']['gpu_only']:,}|{t['alpha']['px']:,}|")
    add('\n同一行可被反复采用。CPU 仍需核对源像素，并复制采样结果。\n')
    add('## 中间图层与最终显示\n')
    add('|手势|完整矩形／选中任务|全矩形采用|采用 GPU 结果的像素|透明混合像素|局部 CPU 回放像素|')
    add('|---|---:|---:|---:|---:|---:|')
    for key,name in GESTURES.items():
        r=current['coverage102'][key]
        u=current['focus90'][key]
        add(f"|{name}|{r['rect']}/{r['jobs']}|{r['all_gpu']}|{u['applied']:,}|{u['mixed']:,}|{d['current76'][key]['cpu']:,}|")
    add('\n中间任务限定在 828 像素宽的目标。完整矩形允许跳过透明区域和复制不透明区域。全矩形采用要求所有像素采用 GPU 混合结果，仍需 CPU 复制到中间缓冲区。多次写入同一位置会重复计数。\n')
    l=d['layers_z107']
    tr=l['trace101']
    r=l['intermediate100']
    a,b=l['kernel_ca22'],l['kernel']
    add(f"整屏中间层共捕获 {r['armed']} 次，全零前景 {sum(x['blank']==828*1792 for x in tr['attempts'])} 次，提交 {r['submitted']} 次。另一条桌面路径确认整屏覆盖 {d['plane72']['whole']} 次，最终多层提交 {d['multi']} 次。\n")
    add(f"CA22 完成 {a['done']}/{a['submitted']}，CA23 完成 {b['done']}/{b['submitted']}，合计超时 {a['timeout']+b['timeout']} 次。CA24 完整任务 {l['texture']['complete']} 次。图层检查告警为 {', '.join(l['errors']) or '无'}。\n")
    if (ROOT/'z107-ram.log').read_text(encoding='utf8').splitlines()[-1]!='Android restored on _a':
        raise ValueError('verify final device state')
    add('本轮只进行一次内存引导，已恢复 Android 原槽位 _a。为腾出空间已核验并回收旧 z89 临时镜像，保留摘要、编译产物和测试日志。\n')
    add('[参数测试](../tools/manet-z107-flags-test.py) · [变更](../tools/manet-z107-routing.py) · [图形回归](../z107-graphics.log) · [回读](../z107-image.log) · [上机](../z107-ram.log) · [原始记录](../dist/xnu-var53c37z107-auto-startup-ram2c-container-t236.log) · [时序](../z107-pacing.log) · [计数核验](../z107-audit.json) · [逐次回执](../z107-receipts.json)')
    return '\n'.join(out)+'\n'


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    runs=json.loads((ROOT/'dist/z107-comparison.json').read_text(encoding='utf8'))
    result,evidence,current=collect(runs)
    body=report(runs,result,evidence,current)
    for name,value in [('audit',result),('receipts',evidence)]:
        (ROOT/f'z107-{name}.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
    dest=ROOT/'docs/MANET-DESKTOP-Z107.md'
    for link in re.findall(r'\]\((\.\./[^)]+)\)',body):
        if not (dest.parent/link).is_file():raise ValueError(link)
    dest.write_text(body,encoding='utf8')
    print(dest)
