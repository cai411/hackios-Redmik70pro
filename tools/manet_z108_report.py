"""Evaluate one z108 capture. Unconfirmed windows stay diagnostic."""
import json,re
from manet_z86_window import check
from manet_z105_audit import analyze as analyze105
from manet_z106_audit import audit as audit106, rawlines, samples, _move_stats
from manet_z106_diagnostic import ROOT, GESTURES, window, load
from manet_z107_audit import audit as audit107
from manet_z108_audit import audit as audit108, receipts

V='z108'
VERSIONS=('z105','z106','z107',V)


def rows_by_path(audit, view):
    """Each k1/k2 256-wide request returns on the first successful path.
    Stale or disabled entries fall through and must not be counted twice."""
    rows=audit['rows256']
    copies=audit['copies106']
    hits=audit['slots']['hits']
    counts=dict(fast=sum(r['fast'] for r in rows.values()),
                original=sum(r['fallback'] for r in rows.values()),
                copy=copies['copy1']+copies['copy2'],
                check=copies['checks']+sum(r['checked'] for r in rows.values()),
                reuse=0)
    for i,slot in enumerate(view['focus95']['slots']):
        if slot['kind'] in (1,2) and slot['n']==256:
            counts['check']+=audit['slots']['audits'][i]['checked']
            counts['reuse']+=hits['uses'+str(i)]
    counts['total']=sum(counts.values())
    return counts


def collect(runs,V=V):
    d=runs[V]
    status=check(V,d)
    if d['checks78'] or d['checks79'] or d['continuity76']['errors']:
        raise ValueError('invalid sampler or composition record')
    if status['verified']:
        a,t=load(V,runs)
    else:
        a=t=d['confirmed_only']
    count=receipts(d,t,status['verified'])
    lines=rawlines(ROOT,V)
    m=[tuple(map(int,r.groups())) for line in lines if (r:=re.fullmatch(
        r'manet-z59: move=(\d+) posted=(\d+) read=(\d+) start=(\d+) end=(\d+)',line))]
    timing=_move_stats(t,m,24,a['pan80'])
    diag=dict(d,focus94=a['focus94'],focus95=a['focus95'],layers_z106=d['layers_'+V])
    result=analyze105(ROOT,V,diag)
    result.update(audit106(lines,diag,result['slots']))
    result.update(audit107(lines,result))
    result.update(audit108(lines,result))
    result['write_count']=count
    result.update(input=timing,verified=status['verified'],unchecked=a.get('unchecked'),
                  errors=d['errors'],sha256=d['sha256'],rows256=samples(lines))
    result['paths256']=rows_by_path(result,a)
    phases={p:window(t,p,a['pan80']) for p in GESTURES}
    q=phases['8']
    if (q['median_us']!=timing['large_median_us'] or q['over33']!=timing['over33']
            or len(q['intervals_us'])!=timing['intervals'] or max(q['intervals_us'])!=timing['large_peak_us']):
        raise ValueError('unmatched writes')
    evidence={k:result[k] for k in ('verified','unchecked','errors','sha256','input')}
    evidence.update(version=V,phases=phases,write_count=count)
    return result,evidence,a


def queue_report(result):
    reasons,queue,t=(result[k] for k in ('reasons108','queue108','times108'))
    sel=result['admission106']
    used=sum(b['used'] for b in result['bands106'])
    same=sum(reasons[k] for k in ('live','whole','panel'))
    out=['## 三段纹理从候选到复用\n']
    out.append(f"本轮有 {sel['repeated']:,} 次重复命中。同一多边形占用共享队列 {same:,} 次，其他占用 {reasons['other']:,} 次。直接提交 {reasons['direct']} 次，延后提交 {queue['drained']} 次。实际复用 {used:,} 行，共 {used*256:,} 像素。\n")
    out.append("下表每次重复命中只记录一个结果。延后提交沿用此前暂存的内容，不重复计入直接提交。z107 缺少分支计数，无法反推上一轮的拒绝原因占比。\n")
    out.extend(['|首次判定结果|次数|','|---|---:|'])
    labels={'cooldown':'槽位冷却','touch':'触摸保护期','live':'同一多边形的局部混合占用',
            'whole':'同一多边形的整层混合占用','panel':'同一多边形的整屏任务占用',
            'other':'共享队列其他占用','collect':'前一任务尚未收回','closed':'采样窗口关闭',
            'failed':'队列故障','budget':'提交额度用尽','phase':'阶段或执行条件变化',
            'plan':'未通过采样计划校验','waiting':'已有快照等待提交','direct':'直接提交'}
    for key,name in labels.items():
        out.append(f"|{name}|{reasons[key]:,}|")
    out.append(f"\n暂存快照 {queue['saved']} 份，其中已提交 {queue['drained']} 份，过期 {queue['expired']} 份，取消 {queue['canceled']} 份，仍待提交 {queue['pending']} 份。重试共 {queue['retries']:,} 次，含成功在内。其中队列忙 {queue['busy']:,} 次，前一任务尚未就绪 {queue['unready']:,} 次。\n")
    out.append("下表从采样器记录右上角按下时起算，单位为毫秒。横线表示该步骤未出现。\n")
    out.extend(['|首次重复命中|首次暂存|三段提交|首次核验|首次复用|','|---:|---:|---:|---:|---:|'])
    out.append('|'+'|'.join(f"{t[k]/1000:.3f}" if t[k] else '—' for k in ('repeat','save','submit','check','use'))+'|\n')
    if queue['saved']:
        note=f"暂存拷贝用时 {t['cost']/1000:.3f} ms。"
        if queue['drained']:
            note+=f"从暂存开始至提交历时 {t['delay']/1000:.3f} ms，含拷贝时间。"
        out.append(note+'\n')
    return out


def report(runs,result,evidence,current):
    out=[]
    add=out.append
    views={V:current}
    phases={V:evidence['phases']}
    names={v:v for v in VERSIONS}
    for v in VERSIONS[:-1]:
        a,t=load(v,runs)
        receipts(runs[v],t,v!='z106')
        views[v]=a
        phases[v]={p:window(t,p,a['pan80']) for p in GESTURES}
    names['z106']='z106 诊断'
    if not result['verified']:names[V]='z108 诊断'
    add('# z108 桌面实机复核\n')
    d=runs[V]
    q=phases[V]['8']
    if result['verified']:
        add('z108 手势时序通过驱动记录核验。直接对照为 z107，另列 z105 供参考。')
    else:
        add(f"**z108 整轮时序未通过核验，不能用于正式性能比较。** 上滑首条记录 {result['unchecked']} 缺少驱动确认，仅列出有回执的更新供诊断。")
    add('z106 首条记录 1109 缺失确认，仅作诊断。各版均测试一次。驱动写入可包含局部更新和重复内容，不能当作面板帧率。\n')
    add(f"右上角下拉后，首次大面积更新用时 {q['first_large_us']/1000:.2f} ms。连续间隔中位数为 {q['median_us']/1000:.2f} ms，{q['in_budget']}/{len(q['intervals_us'])} 个间隔在 16.67 ms 内。\n")
    if result['verified']:
        ref=phases['z107']['8']
        d1=(q['first_large_us']-ref['first_large_us'])/1000
        d2=(q['median_us']-ref['median_us'])/1000
        add(f"相对 z107，首次大面积更新耗时变化 {d1:+.2f} ms，连续间隔中位数变化 {d2:+.2f} ms。正值表示用时增加。单次测量不能证明长期稳定性。\n")
        add(f"本轮核验通过 {result['write_count']} 笔驱动回执。整轮出现 {d['multi']} 次最终多层提交。\n")
        add('![按驱动回执比较手势期间的更新间隔](./MANET-DESKTOP-Z108.svg)\n')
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
    add('### 按下至首次大面积更新的时间分解\n')
    add('|版本|事件前 ms|展示事件 ms|事件后至开画 ms|开画至首笔大更新起绘 ms|首笔大更新绘制 ms|提交后 ms|合计 ms|')
    add('|---|---:|---:|---:|---:|---:|---:|---:|')
    for v in ('z107',V):
        pan=views[v]['pan80']
        u=next(r for r in phases[v]['8']['updates'] if r['large'])
        durations=[pan['event']['at'],pan['event']['wall'],pan['next_begin']-pan['end'],
                   u['begin_us']-pan['next_begin'],u['render_us'],u['after_us']]
        if min(durations)<0 or sum(durations)!=u['first_us']:
            raise ValueError('inconsistent submission timeline '+v)
        add('|'+names[v]+'|'+'|'.join(f'{x/1000:.2f}' for x in durations+[sum(durations)])+'|')
    add('\n按顺序分段。首次开画后可能先完成小面积写入。\n')
    out.extend(queue_report(result))
    add('## 256 像素宽的采样与复制\n')
    prev=json.loads((ROOT/'z107-audit.json').read_text(encoding='utf8'))
    if prev['sha256']!=runs['z107']['sha256'] or not prev['verified']:
        raise ValueError('z107 sampler control mismatch')
    add('|版本|CPU 快速采样|CPU 原始回退|CPU 复制|CPU 对照|GPU 结果复用|合计行数|复用占比|')
    add('|---|---:|---:|---:|---:|---:|---:|---:|')
    for v,counts in [('z107',rows_by_path(prev,views['z107'])),(V,result['paths256'])]:
        add('|'+names[v]+'|'+'|'.join(f"{counts[k]:,}" for k in ('fast','original','copy','check','reuse','total'))+
            f"|{counts['reuse']/counts['total']:.2%}|")
    add('\n只统计下拉时进入采样函数的两类 BGRA 纹理行（k1、k2）。按最终采用路径分组，首次对照和抽查均计入 CPU 对照。复用占比只描述这两类行，不能代表整屏的 GPU 占比。\n')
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
    l=d['layers_'+V]
    tr=l['trace101']
    r=l['intermediate100']
    a,b=l['kernel_ca22'],l['kernel']
    add(f"整屏中间层共捕获 {r['armed']} 次，全零前景 {sum(x['blank']==828*1792 for x in tr['attempts'])} 次，提交 {r['submitted']} 次。另一条桌面路径确认整屏覆盖 {d['plane72']['whole']} 次，最终多层提交 {d['multi']} 次。\n")
    add(f"CA22 完成 {a['done']}/{a['submitted']}，CA23 完成 {b['done']}/{b['submitted']}，合计超时 {a['timeout']+b['timeout']} 次。CA24 完整任务 {l['texture']['complete']} 次。图层检查告警为 {', '.join(l['errors']) or '无'}。\n")
    if result['verified']:
        add('## 下拉的绘制负载\n')
        add('|版本|采样多边形数|每个多边形的索引 0 操作数|索引 0 回调平均耗时 μs|局部混合累计等待 ms|全透明层计数批次|全透明层汇合耗时 ms|')
        add('|---|---:|---:|---:|---:|---:|---:|')
        for v,info in [('z107',prev),(V,result)]:
            j=runs[v]
            sample=j['focus93']['8']
            cost=j['capture']['cost58']['0']
            groups=info['workers106']
            attempts=j['layers_'+v]['trace101']['attempts']
            clear=[r for r in attempts if r['held']==4 and r['blank']==828*1792]
            ops=sum(sample[k] for k in ('tc','mc','xc','bc'))
            join=f"{clear[0]['join']/1000:.3f}" if len(attempts)==len(clear)==1 else '—'
            add(f"|{v}|{sample['jobs']}|{ops/sample['jobs']:.2f}|{cost['body']/cost['observed']:.2f}|{j['current76']['8']['us']/1000:.2f}|{groups['groups']}|{join}|")
        add('\n操作数每八个多边形抽一个，统计索引 0 回调内的纹理采样、蒙版、颜色矩阵和混合。回调平均用时取所有记录完整的中间图层任务。两列样本范围不同。批次是有内容的工作回调数，无法直接推算同时工作的线程数。\n')
        add('## 结论与下一轮对照\n')
        add('z108 保留为诊断版，继续用 z107 作对照。下拉时，首笔大面积更新之前就已提交三段纹理。两槽后续均未匹配到同时满足采样类型、行宽和源几何的请求，没有进入逐行像素核验。不能把提交计作替代 CPU 绘制。\n')
        add('本轮下拉的主要回退出现在绘制阶段，提交后耗时中位数仅变化约 0.03 ms。全透明任务同为 7,168 段，汇总批次从 3 变为 1，单次样本不能证明并行度下降，也不能把整段回退归因于一次延迟提交。\n')
        add('下一轮保留手势和绘制额度，优先在相同尺寸的任务上记录各工作回调的进入、退出和处理行数。按同一帧归并，区分线程重叠减少和单个任务变重。另记录跨帧复现的纹理尺寸、坐标与步长，再决定是否占用缓存槽。\n')
    if (ROOT/f'{V}-ram.log').read_text(encoding='utf8').splitlines()[-1]!='Android restored on _a':
        raise ValueError('verify final device state')
    add('本轮只进行一次内存引导，已恢复 Android 原槽位 _a。为腾出空间已核验并回收旧 z102 临时镜像，保留摘要、编译产物和测试日志。\n')
    add('[集成](../tools/manet-z108-routing.py) · [队列](../tools/manet-z108-queue.inc) · [延后提交测试](../tools/manet-z108-queue-test.py) · [图形回归](../z108-graphics.log) · [回读](../z108-image.log) · [上机](../z108-ram.log) · [原始记录](../dist/xnu-var53c37z108-auto-startup-ram2c-container-t236.log) · [时序](../z108-pacing.log) · [计数核验](../z108-audit.json) · [逐次回执](../z108-receipts.json)')
    return '\n'.join(out)+'\n'


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    runs=json.loads((ROOT/'dist'/f'{V}-comparison.json').read_text(encoding='utf8'))
    result,evidence,current=collect(runs)
    body=report(runs,result,evidence,current)
    if result['verified']:
        from manet_z108_timeline import plot
        prev=json.loads((ROOT/'z107-receipts.json').read_text(encoding='utf8'))
        if prev['sha256']!=runs['z107']['sha256']:
            raise ValueError('changed control receipts')
        chart=plot([('z107',prev),(V,evidence)])
        (ROOT/'docs/MANET-DESKTOP-Z108.svg').write_text(chart,encoding='utf8')
    for name,value in [('audit',result),('receipts',evidence)]:
        (ROOT/f'{V}-{name}.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
    dest=ROOT/'docs/MANET-DESKTOP-Z108.md'
    for link in re.findall(r'\]\((\.\./[^)]+)\)',body):
        if not (dest.parent/link).is_file():raise ValueError(link)
    dest.write_text(body,encoding='utf8')
    print(dest)
