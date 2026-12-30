"""Check production CA stripe counts using independent kernel and CPU records."""
from pathlib import Path
import hashlib,json,re,sys
from manet_var53c37z20d_log import primary,live_transcript
from manet_z22_profile import one,DIST

def analyze(main):
    errors=[]
    def check(ok,why):
        if not ok:errors.append(why)
    def event(head,fields):
        return one(main,'manet-ca22a: '+head+' ',fields)
    k=one(main,'manet-c30: CA22 k ','submitted done timeout pixels')
    u=one('\n'.join(t for t in main.splitlines() if t.startswith('manet-ca22a: sent=')),
          'manet-ca22a: ','sent done failed errno seq pixels slow worst')
    check(0<=u['done']<=k['done']<=k['submitted']<=u['sent']<=96,'request count')
    check(u['sent']==u['done']+u['failed'] and u['done']<=u['seq']<=k['submitted'],'replies')
    check(k['timeout']<=k['submitted']<=k['done']+k['timeout'],'drain')
    # The summary and all step examples share a prefix. Match the summary
    # separately, preserving the strict single-record rule for each sample.
    async_lines=[s for s in main.splitlines() if s.startswith('manet-ca22c: ')]
    ahead=None
    if async_lines:
        summaries='\n'.join(s for s in async_lines if s.startswith('manet-ca22c: sent='))
        ahead=one(summaries,'manet-ca22c: ','sent learning pending hit outside rows')
        samples=[s for s in async_lines if s.startswith('manet-ca22c: sample=')]
        if 'manet-ca22c: unfinished' in async_lines or len(samples)!=min(4,ahead['sent']):
            raise ValueError('incomplete prefetch samples')
        ahead['examples']=[one('\n'.join(samples),f'manet-ca22c: sample={j} ','dx dy y span top rows')
                           for j in range(len(samples))]
    limit=768 if ahead else 256
    check(828*u['done']<=u['pixels']<=k['pixels']<=828*limit*k['done'],'kernel output')
    check(not u['pixels']%828 and not k['pixels']%828,'alignment')
    edges=one(main,'manet-ca22b: ','edge0 edge1 edge2') if 'manet-ca22b:' in main else {}
    groups=[]
    for i,prev in enumerate((0,8,9)):
        g=event(f'g={i}','seen px full crop busy invalid validpx closed delayed attempt refused sent failed')
        g.update(event(f'used={i}','audit bad peak first copy reuse apx fpx cpx rpx stale miss other'))
        plan=event(f'plan={i}','width origin extent coord height line abi stage io')
        g['plan']=plan
        check(g['attempt']==g['sent']+g['refused'] and g['failed']<=g['sent'],f'g{i} submissions')
        check(sum(plan[t] for t in 'width origin extent coord height line abi'.split())==g['refused'],
              f'g{i} refusals')
        check(g['bad']==0 and g['peak']<=2,f'g{i} channel audit')
        for tag,px in [('first','fpx'),('audit','apx'),('copy','cpx'),('reuse','rpx')]:
            check(g[tag]*513<=g[px]<=g[tag]*828,f'g{i} count {tag}')
        handled=sum(g[t] for t in ('first','copy','reuse','audit'))
        total=g['fpx']+g['rpx']+g['cpx']
        edge=g['cpu_edge_px']=edges.get(f'edge{i}',0)
        check(edge<=127*(handled-g['audit']),f'g{i} edge size')
        valid=g['seen']-g['busy']-g['invalid']
        misses=g['stale']+g['miss']+g['other']
        # A snapshot can serve the call that scheduled it at most once.
        # Every pre-existing hit returns immediately, even a CPU audit.
        returned=handled-(valid-misses)
        check(misses==g['closed']+g['delayed']+g['attempt'] and
              misses<=valid and 0<=returned<=g['sent']-g['failed'],f'g{i} return path')
        check(513*valid<=g['validpx']<=828*valid,f'g{i} valid widths')
        g.update(ready=valid-misses,returned_on_submit=returned)
        check(total+g['apx']+edge<=g['validpx']<=g['px'],f'g{i} pixel accounting')
        check(g['full']+g['crop']<=g['seen'] and
              g['busy']+g['invalid']+handled<=g['seen'],f'g{i} span accounting')
        left=g['seen']-g['full']-g['crop']
        rest=g['px']-828*g['full']-588*g['crop']
        check(513*left<=rest<=1024*left,f'g{i} width')
        rows=re.findall(rf'^manet-z16d: row {prev} 0 5 6 ((?:\d+ ){{8}}\d+)\r?$',main,re.M)
        check(len(rows)<=1,f'g{i} duplicate CPU counter')
        calls,audit,bad,wins,fast,px,skipped,orig,opt=list(map(int,rows[0].split())) if rows else [0]*9
        check(calls+handled==g['seen'] and not bad and audit+fast<=calls,f'g{i} CPU count')
        # Accepted CPU trials always return reference pixels. If all widths
        # agree, the trial lengths are known without estimating their cost.
        if g['full']==g['seen'] or g['crop']==g['seen']:
            width=828 if g['full'] else 588
            check(px+skipped+audit*width+total+g['apx']+edge==g['px'],f'g{i} CPU pixels')
        g.update(cpu_calls=calls,cpu_sampling_px=g['px']-total,
                 gpu_fraction=g['fpx']/g['px'] if g['px'] else None,
                 replaced_fraction=total/g['px'] if g['px'] else None)
        groups.append(g)
    def add(key):return sum(q[key] for q in groups)
    check(add('sent')==u['sent'] and add('failed')==u['failed'],'group totals')
    check(add('fpx')+add('cpx')<=u['pixels'],'first-use count')
    check(not (add('fpx')+add('cpx')+add('rpx')) or (u['done'] and add('audit')>=4),'no calibration')
    check(groups[2]['sent']==0,'after last UP')
    if ahead:
        check(bool(edges),'prefetch edges')
        check(ahead['sent']==u['sent'] and ahead['rows']==768 and not groups[0]['sent'],'prefetch scope')
        check(ahead['outside']==add('miss') and ahead['hit']==add('ready')+add('stale'),'prefetch matches')
        check(ahead['learning']<=groups[1]['delayed'] and
              ahead['learning']+ahead['pending']<=add('delayed') and not add('returned_on_submit'),'prefetch wait')
        for e in ahead['examples']:
            check(12<=e['span']<=24 and 0<e['rows']<=768 and 0<e['dx']<2**31 and
                  -2**31<=e['y']<2**31 and -1<=e['top']<4096 and
                  .98*e['dx']-.5<=e['dy']<=1.02*e['dx']+.5,'observed Y step')
    return dict(kernel=k,client=u,groups=groups,errors=errors,prefetch=ahead,
                geometry=[l for l in main.splitlines() if l.startswith('manet-ca22a: shape=')],
                gpu_first_pixels=add('fpx'),copy_pixels=add('cpx'),reused_pixels=add('rpx'),
                audit_pixels=add('apx'),total_pixels=add('px'),cpu_edge_pixels=add('cpu_edge_px'),
                observed_sampling=not errors and add('fpx')>0)

def markdown(p):
    lines=['### CoreAnimation 的投影采样','']
    if p.get('errors'):
        return lines+['统计未通过交叉核对。'+', '.join(p['errors']),'']
    lines+=['仅统计 mode 5 中 513 至 1024 像素的行。首次采样排除等尺寸复制、重复使用和 CPU 抽查。'+
            '每个阶段在 CA 触摸处理时切换，和按驱动完成分段的送屏计数存在时间差。','',
            '| 阶段 | 总像素 | 首次 GPU 采样 | 首次复制 | 复用 | CPU 含抽查 | 首次采样占比 |',
            '|---|---:|---:|---:|---:|---:|---:|']
    for name,q in zip(('前三次手势','下滑','下滑松开后'),p['groups']):
        row=[f'{q[key]:,}' for key in ('px','fpx','cpx','rpx','cpu_sampling_px')]
        fraction=f"{q['gpu_fraction']:.2%}" if q['px'] else '—'
        lines.append('| '+name+' | '+' | '.join(row)+' | '+fraction+' |')
    u,k=p['client'],p['kernel']
    if p.get('prefetch'):
        a=p['prefetch']
        lines+=['',f"测量步长期间回退 {a['learning']:,} 行，等待异步结果期间回退 {a['pending']:,} 行。"
                f"已完成区域中有 {a['hit']:,} 行坐标匹配，另有 {a['outside']:,} 行不匹配。匹配后仍需核对源内容。"]
    if p.get('cpu_edge_pixels'):
        lines+=['',f"右边界由 CPU 补齐的 {p['cpu_edge_pixels']:,} 个像素已计入 CPU 列。"]
    lines+=['',f"客户端请求 {u['sent']} 次，内核完成 {k['done']} 次，超时 {k['timeout']} 次。"
            f"有效回读 {u['done']} 次，输出 {u['pixels']:,} 像素。"
            f"最长调用 {u['worst']/1000:.2f} 毫秒。",'']
    return lines

if __name__=='__main__':
    ver=sys.argv[1] if len(sys.argv)>1 else 'z22a'
    if not re.fullmatch('z22[a-z]',ver):raise SystemExit('bad version')
    path,=DIST.glob(f'xnu-var53c37{ver}-auto-startup-ram2c-container-t351*.log')
    raw=path.read_bytes()
    p=analyze(primary(live_transcript(raw.decode('utf8','replace'))[0]))
    p['raw_sha256']=hashlib.sha256(raw).hexdigest()
    out=DIST/f'desktop-{ver}-projection.json'
    out.write_text(json.dumps(p,indent=2),encoding='utf8')
    print(out)
    print(json.dumps([p['kernel'],p['client'],p['errors']]))
    print([(g['px'],g['fpx'],g['cpx'],g['rpx'],g['gpu_fraction']) for g in p['groups']])
    if p['errors']:raise SystemExit(1)
