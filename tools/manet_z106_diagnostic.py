"""Report z106 confirmed receipts only. Keep the rejected full-window timing visible."""
import hashlib
import json
import re
from pathlib import Path
from statistics import median
from manet_z106_audit import moves

ROOT=Path(__file__).resolve().parents[1]
VERSIONS=('z104','z105','z106')
GESTURES={'4':'左滑','6':'右滑','8':'右上角下拉'}


def load(v,runs):
    d=runs[v]
    raw=ROOT/'dist'/f'xnu-var53c37{v}-auto-startup-ram2c-container-t236.log'
    if hashlib.sha256(raw.read_bytes()).hexdigest()!=d['sha256']:
        raise ValueError('changed trace '+v)
    if v=='z106':
        a=t=d['confirmed_only']
        if (a['verified'] is not False or d['errors']!=['missing verified gesture timing']
            or a['unchecked']!=1109 or t['rows'][0]['frame']!=a['unchecked']
            or t['rows'][0]['fence'] or t['rows'][0]['phase']!=2):
            raise ValueError('unexpected unconfirmed receipt')
    else:
        a,t=d,d['timing']
        if d['errors'] or not d['touch']['timing_verified'] or not d['target_accounting']['verified']:
            raise ValueError('invalid control '+v)
    if d['checks78'] or d['checks79'] or d['continuity76']['errors']:
        raise ValueError('incomplete diagnostic '+v)
    return a,t


def window(t,p,pan):
    h=t['phases'][p]['held']
    start,end=h['start_us'],h['stop_us']
    rows=[r for r in t['rows'] if start<=r['end']<end and r['fence']]
    if (len(rows)!=h['updates'] or
        any(r['end']<=l['end'] or r['fence']!=l['fence']+1 for l,r in zip(rows,rows[1:]))):
        raise ValueError('inconsistent driver acknowledgments')
    cutoff=start+pan['end'] if p=='8' else start
    updates=[]
    for r in rows:
        updates.append(dict(frame=r['frame'],fence=r['fence'],begin_us=r['begin']-start,
            first_us=r['end']-start,render_us=r['render'],after_us=r['after'],pixels=r['pixels'],
            large=r['begin']>=cutoff and r['pixels']>=1000000))
    big=[r for r in updates if r['large']]
    gaps=[b['first_us']-a['first_us'] for a,b in zip(big,big[1:])]
    if not gaps:raise ValueError('insufficient receipts')
    if p=='8' and next(r['first_us'] for r in updates if r['begin_us']>=pan['end'])!=pan['next_write']:
        raise ValueError('inconsistent initial update')
    return dict(held_us=end-start,updates=updates,first_large_us=big[0]['first_us'],
                large_count=len(big),intervals_us=gaps,median_us=median(gaps),
                over33=sum(g*60>2000000 for g in gaps),in_budget=sum(g<=16667 for g in gaps),
                render_median_us=median(r['render_us'] for r in big),
                after_median_us=median(r['after_us'] for r in big))


def label(v):
    return v if v!='z106' else 'z106 诊断'


def report(runs,audit):
    d=runs['z106']
    if audit['verified'] is not False or audit['unchecked']!=d['confirmed_only']['unchecked'] or audit['errors']!=d['errors']:
        raise ValueError('unexpected audit status')
    info,phases={},{}
    for v in VERSIONS:
        a,t=load(v,runs)
        info[v]=a
        phases[v]={p:window(t,p,a['pan80']) for p in GESTURES}
    a=info['z106']
    x=phases['z106']['8']
    mi=audit['input']
    if (mi['verified'] is not False or mi['large_median_us']!=x['median_us'] or
        mi['intervals']!=len(x['intervals_us']) or mi['over33']!=x['over33']):
        raise ValueError('unmatched down gesture')
    evidence=dict(version='z106',verified=False,unchecked=a['unchecked'],errors=d['errors'],
                  sha256=d['sha256'],input=mi,phases=phases['z106'])
    lines=[]
    out=lines.append
    out('# z106 桌面实机诊断\n')
    out(f"**整轮时序未通过验证。** 上滑首条记录 {a['unchecked']} 缺少驱动确认，保留告警 \x60{d['errors'][0]}\x60。z106 排除在正式性能对照之外。下列 z106 时序只取有驱动确认的写入，供定位问题。驱动回执不能换算为面板帧率。\n")
    out(f"右上角下拉后，首次大面积更新在按下后 {x['first_large_us']/1000:.2f} ms 完成。后续 {len(x['intervals_us'])} 个相邻间隔中位数为 {x['median_us']/1000:.2f} ms，{x['in_budget']} 个在 16.67 ms 内。三段 GPU 纹理采样和新增 CPU 直接复制均未命中。连续整屏多层 GPU 合成与稳定 60 帧仍未实现。\n")
    out('## 下拉与首屏\n')
    out('每个版本各一次。时长单位为毫秒。大面积更新要求至少 100 万像素，下拉只计首次展示事件结束后开始绘制的任务。移动间隔按自动手势发出时间计算，更新间隔按相邻大面积写入的完成时间计算。\n')
    out('|版本|移动间隔中位|展示事件|事件后至开画|事件后首次更新距按下|首次大面积更新距按下|大面积更新间隔中位|绘制中位|')
    out('|---|---:|---:|---:|---:|---:|---:|---:|')
    for v in VERSIONS:
        p=info[v]['pan80']
        m=mi if v=='z106' else moves(runs[v])
        w=phases[v]['8']
        values=(m['post_median_us'],p['event']['wall'],p['next_begin']-p['end'],p['next_write'],
                w['first_large_us'],w['median_us'],w['render_median_us'])
        out('|'+label(v)+'|'+'|'.join(f'{i/1000:.2f}' for i in values)+'|')
    out(f"\nz106 的 {mi['count']} 个下拉移动事件中，{mi['before_first_large']} 个在首次大面积更新完成前已投递。连接模块初始化 {a['focus86']['connection']['elapsed']/1000:.2f} ms，玻璃布局 {a['focus86']['glass']['elapsed']/1000:.2f} ms。计时可能重叠。\n")
    out('### z106 已确认的下拉写入\n')
    out('|驱动记录|距按下 ms|绘制 ms|提交后 ms|像素|纳入大面积统计|')
    out('|---|---:|---:|---:|---:|---|')
    for r in x['updates']:
        out(f"|{r['frame']}|{r['first_us']/1000:.2f}|{r['render_us']/1000:.2f}|{r['after_us']/1000:.2f}|{r['pixels']:,}|{'是' if r['large'] else '否'}|")
    out('\n## 256 像素宽纹理\n')
    sel=audit['admission106']
    cp=audit['copies106']
    out(f"三段采样准入候选 {sel['eligible']} 次，提交 {sel['selected']} 次。首槽优先期内暂缓其他候选 {sel['deferred']:,} 次，{sel['age']/1000:.2f} ms 后选中了普通纹理。直接复制的两类计数分别为 {cp['copy1']} 和 {cp['copy2']}，进入复制核验 {cp['checks']} 次。当前计数没有逐项记录几何、标志和准入条件的拒绝原因。\n")
    out('|版本|类型 1 CPU 快速采样行|类型 2 CPU 快速采样行|CPU 参考核验行|原始回退行|GPU 纹理复用像素（所有行宽）|')
    out('|---|---:|---:|---:|---:|---:|')
    for v in VERSIONS:
        c=audit['rows256'][v]
        out(f"|{label(v)}|{c['kind1']['fast']:,}|{c['kind2']['fast']:,}|{sum(z['checked'] for z in c.values()):,}|{sum(z['fallback'] for z in c.values()):,}|{runs[v]['samplers78']['8']['texture']['px']:,}|")
    out('\n各版绘制工作量不同，不能将 CPU 采样行数减少归功于没有命中的新路径。GPU 复用像素按次数累计，可重复并含 CPU 数值修正。\n')
    out('|z106 槽位|源尺寸|行宽|行匹配次数|源变化拒绝|复用次数|')
    out('|---|---|---:|---:|---:|---:|')
    for i,s in enumerate(a['focus95']['slots']):
        h=audit['slots']['hits']
        out(f"|{i+1}|{s['w']}×{s['h']}|{s['n']}|{h['hit'+str(i)]}|{audit['slots']['audits'][i]['stale']}|{h['uses'+str(i)]}|")
    out(f"\n下拉蒙版另有 {d['samplers78']['8']['alpha']['px']:,} 个复用像素，与上表纹理分开计数。\n")
    out('## 中间图层和整屏候选\n')
    out('中间图层按已选入队列的 828 像素宽目标统计。GPU 负责混合，CPU 仍需将结果复制到目标缓冲区。完整矩形允许透明跳过和不透明复制。全矩形采用要求每个像素都采用 GPU 结果。不同任务可能覆盖相同区域。\n')
    out('|版本|手势|完整矩形／任务|全矩形采用|采用 GPU 的像素|局部 CPU 回放像素|大面积间隔中位 ms|16.67 ms 内间隔|')
    out('|---|---|---:|---:|---:|---:|---:|---:|')
    for v in VERSIONS:
        for p,name in GESTURES.items():
            q=info[v]['coverage102'][p]
            w=phases[v][p]
            out(f"|{label(v)}|{name}|{q['rect']}/{q['jobs']}|{q['all_gpu']}|{info[v]['focus90'][p]['applied']:,}|{runs[v]['current76'][p]['cpu']:,}|{w['median_us']/1000:.2f}|{w['in_budget']}/{len(w['intervals_us'])}|")
    l=d['layers_z106']
    b=audit['workers106']
    s=l['trace101']['attempts'][0]
    out(f"\nz106 工作线程将 {b['spans']:,} 段计数合并为 {b['groups']} 次汇总。整屏中间层候选覆盖 {s['covered']:,} 像素，其中前景全零 {s['blank']:,} 像素。保留背景即可，GPU 提交 {s['issue']} 次，CPU 回放 {s['replay']} 像素。工作线程执行及同步耗时 {s['join']/1000:.3f} ms。汇总减少的是计数操作。\n")
    out(f"另一条桌面路径有 {d['plane72']['issued']} 笔整屏尺寸请求，实际采用 {d['plane72']['used']:,} 像素，完整覆盖 {d['plane72']['whole']} 次。最终多层提交 {d['multi']} 次。CA22 完成 {l['kernel_ca22']['done']}/{l['kernel_ca22']['submitted']}，CA23 完成 {l['kernel']['done']}/{l['kernel']['submitted']}，合计超时 {l['kernel_ca22']['timeout']+l['kernel']['timeout']} 次。\n")
    for v in VERSIONS:
        errors=runs[v]['layers_'+v]['errors']
        if errors:out(f"{v} 图层核验告警为 {', '.join(errors)}。\n")
    out('## 复核和记录\n')
    out('z91 临时镜像校验后已回收，保留摘要、源码、编译产物和实机日志。z106 首次[启动前校验](../z106-preflight-084927.log)在 40% 中断，当时尚未引导。沿用已回读镜像，完成一次内存引导测试，手机已恢复 Android 原槽位 \x60_a\x60。\n')
    out('[镜像回读](../z106-image.log) · [引导和恢复](../z106-ram.log) · [原始日志](../dist/xnu-var53c37z106-auto-startup-ram2c-container-t236.log) · [时序告警](../z106-pacing.log) · [独立检查](../z106-window-only.log) · [核验结果](../z106-audit.json) · [分手势回执](../z106-receipts.json)\n')
    out('[三段采样](../tools/manet-z106-strips.inc) · [直接复制](../tools/manet-z106-copy.py) · [整屏计数](../tools/manet-z106-batch.py) · [离线分析](../tools/manet_z106_diagnostic.py)')
    return evidence,'\n'.join(lines)+'\n'


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    runs=json.loads((ROOT/'dist/z106-comparison.json').read_text(encoding='utf8'))
    audit=json.loads((ROOT/'z106-audit.json').read_text(encoding='utf8'))
    evidence,body=report(runs,audit)
    dest=ROOT/'docs/MANET-DESKTOP-Z106.md'
    (ROOT/'z106-receipts.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf8')
    for link in re.findall(r'\]\((\.\./[^)]+)\)',body):
        if not (dest.parent/link).is_file():raise ValueError(link)
    dest.write_text(body,encoding='utf8')
    print(dest)
