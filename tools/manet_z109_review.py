"""Review one z109 capture without changing z107 or z108 control evidence."""
import json
from manet_z23_layers import record
from manet_z106_audit import rawlines
from manet_z108_report import collect, ROOT, GESTURES
from manet_z108_timeline import plot

V='z109'


def counters(lines):
    history=record(lines,'manet-z109: ','seen cold changed later fallback blocked packed first a0 m0 a1 m1')
    geo=record(lines,'manet-z109g: ','tested kind width x step bounds adapt exact')
    groups=[record(lines,f'manet-z109w: bin={i} ',
             'jobs empty overflow invalid calls one overlap peak parts pixels total active multi') for i in range(3)]
    if history['seen']!=sum(history[k] for k in ('cold','changed','later','fallback')) or not (
            history['blocked']<=min(history['packed'],history['cold']) and history['packed']<=history['seen']):
        raise ValueError('history totals')
    for i in ('0','1'):
        m,a=history['m'+i],history['a'+i]
        if m>3 or (not m and a) or (m==1 and a<4000) or (m==2 and a<16667):
            raise ValueError('history age')
    if geo['tested']!=sum(geo[k] for k in ('kind','width','x','step','bounds','adapt','exact')):
        raise ValueError('packed geometry')
    for g in groups:
        n=g['jobs']
        if (g['invalid'] or g['peak']>16 or g['parts']>g['calls'] or
            g['one']+g['overlap']>n or not 2*n-g['one']<=g['calls']<=16*n or
            not g['multi']<=g['active']<=g['total'] or
            g['total']+1<g['active']+g['multi'] or
            (g['multi'] and not g['overlap']) or (g['overlap'] and g['peak']<2)):
            raise ValueError('inconsistent callback lifetimes')
    return dict(history109=history,geometry109=geo,groups109=groups)


def report(runs):
    result,evidence,view=collect(runs,V)
    result.update(counters(rawlines(ROOT,V)))
    group=result['groups109'][2]
    work=result['workers106']
    if not group['overflow'] and (group['parts']!=work['groups'] or group['pixels']!=work['covered']):
        raise ValueError('whole polygon callback totals')
    refs={}
    for v in ['z107','z108']:
        r=json.loads((ROOT/f'{v}-receipts.json').read_text(encoding='utf8'))
        if r['sha256']!=runs[v]['sha256'] or not r['verified']:
            raise ValueError('control '+v)
        refs[v]=r
    refs[V]=evidence
    d=runs[V]
    t=d['samplers78']['8']['texture']
    if t['uses']!=sum(result['slots']['hits'][f'uses{i}'] for i in range(2)):
        raise ValueError('reuse mismatch')
    if (ROOT/f'{V}-ram.log').read_text(encoding='utf8').splitlines()[-1]!='Android restored on _a':
        raise ValueError('unknown device state')
    out=['# z109 桌面下拉与纹理复用','']
    if result['verified']:
        out+=['本轮手势回执完整。以 z107 为对照，z108 用于定位回退。','',
              '![大面积更新间隔](./MANET-DESKTOP-Z109.svg)','']
        chart=plot([(v,refs[v]) for v in ('z107',V)])
        (ROOT/'docs/MANET-DESKTOP-Z109.svg').write_text(chart,encoding='utf8')
    else:
        out+=['本轮缺少完整回执，z109 只作诊断，不能用于正式性能比较。','']
    out+=['每次写入至少 100 万像素，下拉从首次展示事件结束后的绘制开始统计。驱动写入允许包含重复内容，不能代表面板帧率。时间单位为毫秒。','',
          '|手势|版本|首次更新|绘制中位|提交后中位|间隔中位|16.67 ms 内|','|---|---|---:|---:|---:|---:|---:|']
    for p,label in GESTURES.items():
        for v,r in refs.items():
            w=r['phases'][p]
            vals=[w[k] for k in ('first_large_us','render_median_us','after_median_us','median_us')]
            out.append(f'|{label}|{v}|'+''.join(f'{u/1000:.2f}|' for u in vals)+f"{w['in_budget']}/{len(w['intervals_us'])}|")
    out+=['','## 下拉期间的工作回调','',
          '|目标|任务|单回调任务|有重叠任务|回调峰值|重叠时间占比|超出记录容量|无回调|',
          '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name,g in zip(('其他中间层','828 × 1792 中间层','整层候选'),result['groups109']):
        ratio=f"{g['multi']/g['active']:.1%}" if g['active'] else '—'
        out.append(f"|{name}|{g['jobs']}|{g['one']}|{g['overlap']}|{g['peak']}|{ratio}|{g['overflow']}|{g['empty']}|")
    out+=['','普通中间层每八个多边形抽一个，整层候选逐个记录。按同一多边形内至少两个回调重叠的时间除以所有回调的时间并集。可能含线程被调度挂起的时间，不能推算物理核心占用率。','',
          '## 下拉期间的纹理复用','',
          '|版本|实际复用行数|采用像素|仅 GPU 计算的像素|源变化拒绝|首次对照和抽查|',
          '|---|---:|---:|---:|---:|---:|']
    for v in refs:
        a=runs[v]['samplers78']['8']['texture']
        out.append(f"|{v}|{a['uses']}|{a['px']:,}|{a['gpu_only']:,}|{a['stale']}|{a['checked']}|")
    h,g=result['history109'],result['geometry109']
    out+=['',f"筛选记录 {h['seen']:,} 次，暂缓 {h['cold']:,} 次。目标编号变化后通过 {h['changed']:,} 次，间隔足够长通过 {h['later']:,} 次，等待上限后放行 {h['fallback']:,} 次。",
          '',f"三段纹理几何完全匹配 {g['exact']:,} 次，尺寸变化且采样边界兼容 {g['adapt']:,} 次。此后仍须检查采样位置、两行源像素和输出。实际复用三段纹理 {sum(x['used'] for x in result['bands106']):,} 行。",
          '',f"最终整屏多层提交 {d['multi']} 次。原始记录与计数可在 [逐次回执](../z109-receipts.json) 和 [计数核验](../z109-audit.json) 中复查。"]
    for name,data in [('receipts',evidence),('audit',result)]:
        (ROOT/f'z109-{name}.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    (ROOT/'docs/MANET-DESKTOP-Z109.md').write_text('\n'.join(out)+'\n',encoding='utf8')


if __name__=='__main__':
    report(json.loads((ROOT/'dist/z109-comparison.json').read_text(encoding='utf8')))
