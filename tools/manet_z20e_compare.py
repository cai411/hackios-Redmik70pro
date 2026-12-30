"""Compare scripted gesture intervals with no phase padding or simulated swaps."""
from pathlib import Path
import hashlib,json,re,sys
from manet_var53c37z20d_log import desktop,primary,live_transcript
from manet_var53c37z20e_log import measure
from manet_var53c37z16b_log import END,owner
from manet_var53c37z20a7_log import check as check_offscreen
from manet_z20_timing import PHASES,timeline,write_view

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'dist'
def producer(main):
    """Only precise counters from the known display thread, never replay lines."""
    try:
        tid=owner(main)
    except ValueError:
        return dict(samples=0)
    by_id={}
    for line in END.findall(main):
        q={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
        if q['tid']!=tid or q['precise']!=1 or q['same']!=1 or q['gap']<50000:
            continue
        if not 0<=q['usr']<=q['cpu']<=q['runnable']<=q['gap']:
            continue
        if by_id.setdefault(q['id'],q)!=q:
            by_id[q['id']]=None
    valid=[q for q in by_id.values() if q]
    if not valid:return dict(samples=0)
    total=sum(q['gap'] for q in valid)
    return dict(samples=len(valid),tid=tid,elapsed_us=total,
        user_us=sum(q['usr'] for q in valid),
        kernel_us=sum(q['cpu']-q['usr'] for q in valid),
        ready_us=sum(q['runnable']-q['cpu'] for q in valid),
        off_us=sum(q['gap']-q['runnable'] for q in valid))

def separate_d31(main):
    """Split the z87, z88, z89, z90, z91, z92, z93, z94, z95, z96, z97, z98, z99, z100, z101, z102, z103, z104, z105 and z106 client streams from D31 lines without changing the file.

    Only accept a whole contiguous, lossless run bounded by the D32 footer.
    Recheck the decoded driver receipts against the original byte order.
    """
    tag='manet-c30: D31 '
    if not any(tag in line and not line.startswith(tag) for line in main.splitlines()):
        return main
    footer=re.findall(r'^manet-c30: D32 records=(\d+) lost=0$',main,re.M)
    rows=list(re.finditer(r'manet-c30: D31(?: [0-9]+){26}\n',main))
    if not rows or footer!=[str(len(rows))] or main.count(tag)!=len(rows):
        raise ValueError('unverified D31 stream')
    a,b=rows[0].start(),rows[-1].end()
    ids=[int(m[0].split()[3]) for m in rows]
    if (main[a-1:a]!='\n' or not main.startswith('manet-c30: D32 ',b)
            or ids!=list(range(ids[0],ids[0]+len(ids)))):
        raise ValueError('D31 bounds or frame sequence')
    client=''.join(main[x.end():y.start()] for x,y in zip(rows,rows[1:]))
    split=main[:a]+client+''.join(m[0] for m in rows)+main[b:]
    before,after=[],[]
    measure(main,trace=before)
    measure(split,trace=after)
    if len(main)!=len(split) or len(before)!=len(rows) or before!=after:
        raise ValueError('driver receipt mismatch after separating logs')
    return split

def inspect(path):
    raw=path.read_bytes()
    live=live_transcript(raw.decode('utf8','replace'))[0]
    main=primary(live)
    if path.name.startswith(('xnu-var53c37z87-', 'xnu-var53c37z88-', 'xnu-var53c37z89-', 'xnu-var53c37z90-', 'xnu-var53c37z91-', 'xnu-var53c37z92-', 'xnu-var53c37z93-', 'xnu-var53c37z94-', 'xnu-var53c37z95-', 'xnu-var53c37z96-', 'xnu-var53c37z97-', 'xnu-var53c37z98-', 'xnu-var53c37z99-', 'xnu-var53c37z100-', 'xnu-var53c37z101-', 'xnu-var53c37z102-', 'xnu-var53c37z103-', 'xnu-var53c37z104-', 'xnu-var53c37z105-', 'xnu-var53c37z106-', 'xnu-var53c37z107-', 'xnu-var53c37z108-', 'xnu-var53c37z109-')):
        main=separate_d31(main)
    compact='manet-c30: D31 ' in main or 'manet-c30: D32 ' in main
    trace=[]
    data=measure(main,trace=trace) if compact else desktop(main)
    tail=data['tail']
    data['tail_comparable']=bool(tail.get('contiguous') and not data['errors'] and
          all(data['phases'][p]['samples'] for p in range(6,10)))
    if 'manet-c30: d30 f=' not in main and not compact:
        data['legacy']=True
    # Samples refer to completed swaps in retained log windows. Early frames
    # can be missing even when no discontinuity remains inside a window.
    data['source']=path.name
    data['sha256']=hashlib.sha256(raw).hexdigest()
    if 'manet-z27: pixels=' in main:
        offscreen=check_offscreen(raw)
        data['copy_proof']={k:v for k,v in offscreen['metal_z19'].items() if k!='events'}
        data['queue3_proof']=offscreen['draw_z20a7']
        data['verification']={name:offscreen.get(name) for name in
              ('returned_z19','import_verified_z20a5','verified_z20a7','functional_z16f1','verified_z19')}
        data['queue3_readback']=bool(offscreen['verified_z20a7'] and data['queue3_proof'].get('hash')=='5420b5c5')
    else:
        data['queue3_readback']=False
    data['retired']=re.findall(r'manet-z16k: retired=(\d+) fence=(\d+) surface=(\d+) complete=(\d+)',main)
    if compact:
        data['timing']=timeline(main,data,trace)
        recent=re.fullmatch(r'xnu-var53c37(z22[a-z]?|z23|z24)-auto-startup-ram2c-container-t351[a-c]?\.log',path.name)
        if not recent:
            recent=re.fullmatch(r'xnu-var53c37(z24[dp]|z25|z26|z27r?|z28|z29|z30|z31|z32|z33|z34|z35|z36|z37|z38|z39|z40|z41|z42|z43|z44)-auto-startup-ram2c-container-t301\.log',path.name)
        if not recent:
            recent=re.fullmatch(r'xnu-var53c37(z45|z46|z47|z48|z49|z50|z51|z52|z53|z54|z55|z56|z57|z58|z59|z60|z61|z62|z63r|z63|z64|z65|z66|z67|z68|z69|z70|z71|z72|z72b|z73|z74|z75|z75b|z76|z77|z78|z79|z80|z80b|z81|z82|z83|z84|z85|z85b|z86|z87|z88|z89|z90|z91|z92|z93|z94|z95|z96|z97|z98|z99|z100|z101|z102|z103|z104|z105|z106|z107|z108|z109)-auto-startup-ram2c-container-t236\.log',path.name)
        if recent:
            if data['timing'].get('reason')=='final fence or surface':
                data['timing']=timeline(main,data,trace,receipt_review=True)
            if (data['timing'].get('reason')=='final fence or surface' and
                    not any(x in main for x in ('manet-z16k: retired','manet-c30: stopV','manet-z16u: status'))
                    and all(r['m']==1 or (r['m']==2 and r['s'] and r['l']==1 and
                            not any(r[k] for k in 'n e px c g w b v d r bad err'.split())) for r,_ in trace)):
                from manet_z20_timing import interval_rows
                data['diagnostic']=dict(interval_rows(main,trace),verified=False,reason='missing retirement')
        # z24 shares the timing receipts, but has separate layer counters.
        if recent:
            if recent[1] in ('z23','z24','z24d','z24p','z25','z26','z27','z27r','z28','z29','z30','z31','z32','z33','z34','z35','z36','z37','z38','z39','z40','z41','z42','z43','z44','z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                from manet_z23_layers import analyze as projection
                key='layers_'+recent[1]
            elif recent[1]=='z22':
                from manet_z22_profile import analyze as projection
                key='projection_z22'
            else:
                from manet_z22a_profile import analyze as projection
                key='stripe'
            try:
                data[key]=projection(main,require_texture=True) if recent[1].startswith(('z24','z25','z26','z27','z27r','z28','z29','z30','z31','z32','z33','z34','z35','z36','z37','z38','z39','z40','z41','z42','z43','z44','z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109')) else projection(main)
            except ValueError as e:
                data[key]=dict(errors=[str(e)])
        if re.fullmatch(r'xnu-var53c37z21[ab]?-auto-startup-ram2c-container-t351[a-c]?\.log',path.name):
            from manet_z21_analysis import analyze
            data['kernel_timing_gate']=data['timing'].get('reason','pass')
            if data['kernel_timing_gate']=='final fence or surface':
                data['timing']=timeline(main,data,trace,receipt_review=True)
            data['ca']=analyze(main,trace,bool(data['timing'].get('rows')),
                               triple=path.name.startswith(('xnu-var53c37z21a-','xnu-var53c37z21b-')))
            if path.name.startswith('xnu-var53c37z21b-'):
                from manet_z21b_profile import analyze as profile
                try:
                    data['profile']=dict(valid=True,**profile(main))
                except ValueError as e:
                    data['profile']=dict(valid=False,error=str(e))
    if path.name.startswith(('xnu-var53c37z20f-', 'xnu-var53c37z22d-', 'xnu-var53c37z23-', 'xnu-var53c37z24-', 'xnu-var53c37z24d-', 'xnu-var53c37z24p-', 'xnu-var53c37z25-', 'xnu-var53c37z26-', 'xnu-var53c37z27-', 'xnu-var53c37z27r-', 'xnu-var53c37z28-', 'xnu-var53c37z29-', 'xnu-var53c37z30-', 'xnu-var53c37z31-', 'xnu-var53c37z32-', 'xnu-var53c37z33-', 'xnu-var53c37z34-', 'xnu-var53c37z35-', 'xnu-var53c37z36-', 'xnu-var53c37z37-', 'xnu-var53c37z38-', 'xnu-var53c37z39-', 'xnu-var53c37z40-', 'xnu-var53c37z41-', 'xnu-var53c37z42-', 'xnu-var53c37z43-', 'xnu-var53c37z44-', 'xnu-var53c37z45-', 'xnu-var53c37z46-', 'xnu-var53c37z47-', 'xnu-var53c37z48-', 'xnu-var53c37z49-', 'xnu-var53c37z50-', 'xnu-var53c37z51-', 'xnu-var53c37z52-', 'xnu-var53c37z53-', 'xnu-var53c37z54-', 'xnu-var53c37z55-', 'xnu-var53c37z56-', 'xnu-var53c37z57-', 'xnu-var53c37z58-', 'xnu-var53c37z59-', 'xnu-var53c37z60-', 'xnu-var53c37z61-', 'xnu-var53c37z62-', 'xnu-var53c37z63r-', 'xnu-var53c37z63-', 'xnu-var53c37z64-', 'xnu-var53c37z65-', 'xnu-var53c37z66-', 'xnu-var53c37z67-', 'xnu-var53c37z68-', 'xnu-var53c37z69-', 'xnu-var53c37z70-', 'xnu-var53c37z71-', 'xnu-var53c37z72-', 'xnu-var53c37z72b-', 'xnu-var53c37z73-', 'xnu-var53c37z74-', 'xnu-var53c37z75-', 'xnu-var53c37z75b-', 'xnu-var53c37z76-', 'xnu-var53c37z77-', 'xnu-var53c37z78-', 'xnu-var53c37z79-', 'xnu-var53c37z80-', 'xnu-var53c37z80b-', 'xnu-var53c37z81-', 'xnu-var53c37z82-', 'xnu-var53c37z83-', 'xnu-var53c37z84-', 'xnu-var53c37z85-', 'xnu-var53c37z85b-', 'xnu-var53c37z86-', 'xnu-var53c37z87-', 'xnu-var53c37z88-', 'xnu-var53c37z89-', 'xnu-var53c37z90-', 'xnu-var53c37z91-', 'xnu-var53c37z92-', 'xnu-var53c37z93-', 'xnu-var53c37z94-', 'xnu-var53c37z95-', 'xnu-var53c37z96-', 'xnu-var53c37z97-', 'xnu-var53c37z98-', 'xnu-var53c37z99-', 'xnu-var53c37z100-', 'xnu-var53c37z101-', 'xnu-var53c37z102-', 'xnu-var53c37z103-', 'xnu-var53c37z104-', 'xnu-var53c37z105-', 'xnu-var53c37z106-', 'xnu-var53c37z107-', 'xnu-var53c37z108-', 'xnu-var53c37z109-')):
        from manet_z23_touch import analyze as touch_events
        data['touch']=touch_events(main,data)
    data['end_samples']=producer(main)
    data['spotlight_aborts']=len(set(re.findall(r'hakios: crash Spotlight\[(\d+)\] signal 6\b',main)))
    data['device_frames_per_second']=None
    return data

def metric(v):
    return '—' if v is None else str(v) if isinstance(v,int) else f'{v:.2f}'

def report(data):
    lines=['# Manet 桌面实机对比','',
           '比较后半段保留的连续记录，涵盖右滑、右滑松手、下滑和下滑松手。各版开头可能被覆盖。时间单位为毫秒，每秒提交按驱动完成间隔计算，包含相同画面。独立面板扫描帧率未知。','',
           '| 版本 | 间隔数 | 每秒提交 | P95 | 最长 | 超过 50 ms | 驱动平均 | 上次完成到下次提交平均 | 按住下滑每秒提交 | 按住下滑绘制平均 |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k,d in data.items():
        t=d['tail']; p=d['phases'][8]
        if not d['tail_comparable']:
            lines.append(f"| [{k}]({d['source']}) | 阶段缺失或不连续 | — | — | — | — | — | — | — | — |")
            continue
        vals=[t.get('swap_hz'),t.get('p95_ms'),t.get('peak_ms'),t.get('over50'),t.get('driver_ms'),t.get('gap_ms'),p.get('swap_hz'),p.get('render_ms')]
        lines.append(f"| [{k}]({d['source']}) | {t['samples']} | "+' | '.join(metric(v) for v in vals)+' |')
    for k,d in data.items():
        if d.get('legacy'):continue
        t=d['tail']
        lines+=['',f'## {k}','']
        if d.get('diagnostic'):
            lines+=['**仅供卡顿诊断。** 逐帧记录连续，但缺少内核末次完成与安全退出记录，也没有用户态回执。完整时序校验未通过。下方计数仅来自逐帧记录。','']
        if not d.get('queue3_readback') and d.get('queue3_proof',{}).get('pixels_match'):
            lines+=['独立 Metal 测试的回读像素匹配，但整条验证链未通过。','']
        if d.get('timing',{}).get('receipt'):
            rec=d['timing']['receipt']
            lines+=[f"原始自动校验缺少内核 retired 和 stopV 两行，未通过。单独复核采用 NativeMetal 的完成回执，"
                    f"任务 {rec['jobs']}、完成信号 {rec['fence']}、表面 {rec['surface']} 与末次 GPU 写入一致。"
                    "任务 1 用于预热。逐帧统计只含自动手势，保留首次校验结果。",'']
        if 'ca' in d:
            ca=d['ca']
            if ca['errors']:
                lines+=['CoreAnimation 记录未通过交叉校验，未将混合次数计为有效结果。','']
            else:
                client=ca['client']
                lines+=[f"CoreAnimation 共记录 {client['total']} 次 256 像素混合。当次调用取回并采用 GPU 结果 {ca['direct_rows']} 次，"
                        f"后续调用完整匹配两层输入并复用 {client['hits']} 次。异步回读匹配到显示提交的有 {ca['correlated_banks']} 批。"
                        f"同步调用中有 {ca['same_interval_rows']} 次落在更新帧的绘制时间内。时间重合无法确定目标表面。",'']
                if ca['stacks']:
                    stacks=ca['stacks']
                    lines+=[f"同步调用中，三层按顺序混合并写回 {stacks['used']} 行，三层重叠 {stacks['shared_pixels']} 个像素。"
                            f"送屏端收到多个独立表面的有效提交有 {ca['full_surface_multilayer_swaps']} 次。两项单独统计。",'']
        if 'profile' in d:
            from manet_z21b_profile import markdown
            lines+=markdown(d['profile'])+['### 自动手势与送屏','']
        if k in ('z23','z24','z24d','z24p','z25','z26','z27','z27r','z28','z29','z30','z31','z32','z33','z34','z35','z36','z37','z38','z39','z40','z41','z42','z43','z44','z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') and 'layers_'+k in d:
            from manet_z23_layers import markdown
            lines+=markdown(d['layers_'+k])+['### 自动手势与送屏','']
        if k.startswith('z22') and 'stripe' in d:
            from manet_z22a_profile import markdown
            lines+=markdown(d['stripe'])+['### 自动手势与送屏','']
        if d.get('all_logged'):
            a=d['retained']
            lines+=[f"四组手势共 {a['samples']} 次连续完成，耗时 {a['elapsed_us']/1e6:.3f} 秒。平均每秒提交 {a['swap_hz']:.2f} 次，核实 GPU 更新 {metric(a['confirmed_per_second'])} 次/秒。"
                    f"其中 GPU 更新 {a['gpu']} 次，重复 {a['duplicate']} 次，未确认 {a['unconfirmed']} 次。"
                    f"P95 为 {a['p95_ms']:.2f}，最长 {a['peak_ms']:.2f}。超过 60 Hz 帧预算 {a['over_budget']} 次，超过 50 毫秒 {a['over50']} 次，超过 100 毫秒 {a['over100']} 次。",'']
            lines+=[f"按相邻完成时刻划分，平均每帧在 SwapBegin 前等待 {a['before_begin_ms']:.2f}，区间内从 SwapBegin 到提交花费 {a['exposed_render_ms']:.2f}，提交后到完成花费 {a['after_submit_ms']:.2f}。"]
            if a['over50']:
                lines+=[f"在超过 50 毫秒的间隔中，提交前的时间占 {a['late_gap_fraction']:.1%}。"]
            lines+=['']
        else:
            lines+=['日志不足以确认四组手势的连续记录，未推算全程速率。','']
        if d['tail_comparable']:
            lines+=[f"后半段核实 GPU 更新 {t['gpu']} 次，重复 {t['duplicate']} 次，未确认 {t['unconfirmed']} 次。",'']
        lines+=[f"全部保留的自动手势记录中，核实 GPU 更新 {d['verified_gpu_swaps']} 次，{d['whole']} 次写满 1440 × 3200，{d['multi']} 次收到多层输入。面板内存抽查 {d['sample_pairs']} 对像素，发现 {d['bad']} 对不一致。",'']
        lines+=['| 阶段 | 间隔数 | 每秒提交 | P95 | 绘制平均 | 驱动平均 | GPU 更新 | 重复 | 未确认 |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for n,name in enumerate(PHASES,2):
            a=d['phases'][n]
            vals=[a.get(x) for x in ('swap_hz','p95_ms','render_ms','driver_ms','gpu','duplicate','unconfirmed')]
            lines.append(f"| {name} | {a['samples']} | "+' | '.join(metric(v) for v in vals)+' |')
        held=[(p,q['held']) for p,q in d.get('timing',{}).get('phases',{}).items() if 'held' in q]
        if held:
            lines+=['','### 从按下到松开的实际时间窗口','',
                    '按输入事件发出的时间截取，包含按下，排除松开。只统计在窗口内完成的 GPU 写入，包含可能在按下前开始绘制的帧。最长空档包括两端边界。该口径与按驱动完成间隔分段的历史指标分开比较。','',
                    '| 手势 | 时长 ms | 写入次数 | 写入每秒 | 按下派发结束前已开始绘制 | 最长空档 ms | 超过两个 60 Hz 周期的空档 |',
                    '|---|---:|---:|---:|---:|---:|---:|']
            for p,q in held:
                lines.append(f"| {PHASES[int(p)-2]} | {q['elapsed_us']/1000:.2f} | {q['updates']} | "
                             f"{q['rate']:.2f} | {q['carry_in']} | {q['peak_gap_us']/1000:.2f} | {q['over_2_periods']} |")
            if all(q.get('breakdown_us') for _,q in held):
                lines+=['','按住期间各阶段占用的时间按与手势窗口相交的部分计算。绘制到提交包括线程调度和同步等待。提交后也包括驱动与回读时间，各项不能直接换算成 CPU 或 GPU 利用率。','',
                        '| 手势 | 绘制前等待 | 绘制到提交 | 提交到完成 | 时间戳取整差 μs |',
                        '|---|---:|---:|---:|---:|']
                for p,q in held:
                    part=q['breakdown_us']
                    values=[f"{part[k]/q['elapsed_us']:.1%}" for k in ('idle','render','after')]
                    lines.append(f"| {PHASES[int(p)-2]} | "+' | '.join(values)+f" | {part['rounding']} |")
        if d.get('timing',{}).get('rows'):
            lines+=['', '### GPU 写入间隔','',
                    '仅统计同一阶段内相邻的两次有效写入，跳过重复提交。静止画面也会拉长间隔。事件延迟从输入事件发出算到派发结束后才开始绘制的首次有效写入，无法说明该画面是否由手势触发或何时被人眼看到。','',
                    '| 阶段 | GPU 写入每秒 | 间隔数 | P95 | 最长 | 最后写入到阶段末 | 90–110 毫秒提交数 | 事件延迟 |',
                    '|---|---:|---:|---:|---:|---:|---:|---:|']
            for n,x in d['timing']['phases'].items():
                values=[1e6*x['confirmed']/x['duration_us'],x['pairs']]
                values.extend(x[key]/1000 if x.get(key) is not None else None for key in ('p95_us','peak_us','trailing_us'))
                values.extend([x['near100'],x['next_update_us']/1000 if x.get('next_update_us') is not None else None])
                lines.append(f"| {PHASES[n-2]} | "+' | '.join(metric(v) for v in values)+' |')
        if d.get('all_logged'):
            lines+=['','### 最长的十个完成间隔','',
                    '前三段按时间顺序相加得到总时长。GPU 执行已包括在提交后用时里。空白表示没有可核对的 GPU 完成。','',
                    '| 帧号 | 阶段 | 开始前 | 绘制中 | 提交后 | 总时长 | GPU 执行 | 完成信号 |',
                    '|---:|---|---:|---:|---:|---:|---:|---:|']
            for f in d['longest']:
                ms=[metric(f[key]/1000 if f[key] is not None else None) for key in
                    ('before_begin_us','render_us','after_submit_us','dt_us','gpu_us')]
                lines.append(f"| {f['frame']} | {PHASES[f['phase']-2]} | "+' | '.join(ms)+f" | {metric(f['fence'])} |")
        if 'manual' in d:
            m=d['manual']
            lines+=['',f"自动手势窗口外独立记录 {m['rows']} 次，核实 GPU 更新 {m['verified']} 次，包含 {m['whole']} 次整屏写入，重复 {m['duplicates']} 次，未确认 {m['unconfirmed']} 次，失败 {m['failures']} 次。"]
        e=d['end_samples']
        if e['samples']:
            lines+=['',f"主显示线程有 {e['samples']} 个可核对的慢提交采样，用户态占 {e['user_us']/e['elapsed_us']:.1%}，可运行但未调度的时间占 {e['ready_us']/e['elapsed_us']:.1%}。这些采样仅覆盖部分相邻 SwapEnd，不能代表所有帧。"]
        if d['spotlight_aborts']:
            lines+=['',f"本轮主日志中有 {d['spotlight_aborts']} 个 Spotlight 进程因信号 6 退出。记录覆盖测试窗口以外的时间，无法确认对帧率的影响。"]
        if d.get('queue3_proof',{}).get('overlap'):
            result='通过' if d['queue3_readback'] else '未通过'
            lines+=['',f"独立的队列 3 回读与帧缓冲统计共用一行。首次自动判定缺失。按原始字节复核命令顺序、等待完成、像素、填充、哈希和释放后，结果为{result}。该项不参与桌面统计。"]
        if d.get('copy_proof',{}).get('joined_copy_lines'):
            result='通过' if d['queue3_readback'] else '未通过'
            lines+=['',f"独立的 Metal 复制日志中，{d['copy_proof']['joined_copy_lines']} 条记录与被截断的帧缓冲统计连在一起。初次自动校验失败。按原始日志复核加载、复制、回读以及后续离屏绘制的结果为{result}。"]
        if d.get('copy_proof',{}).get('joined_completion_lines'):
            result='通过' if d['queue3_readback'] else '未通过'
            lines+=['',f"Metal 复制完成记录接在 191 字节的帧缓冲统计之后。按原始记录复核复制顺序、像素回读及后续离屏绘制，结果为{result}。该测试在手势后执行，未计入桌面绘制。"]
    lines+=['','GPU 更新要求完成序号、输入表面、目标抽查和屏幕内存回读均符合预期。驱动接收系统送来的 BGRA 图层。应用内部的绘制和 CoreAnimation 预合成仍可能由 CPU 执行。绘制段可能和上一帧重叠，各段用时不能直接相加。日志环形缓存可能覆盖开头。各轮单次测量，无法单独归因于某项改动。','']
    return '\n'.join(lines)
if __name__=='__main__':
    if len(sys.argv)<2:raise SystemExit('pass at least one desktop version')
    data={}
    for ver in sys.argv[1:]:
        if not re.fullmatch('(?:z20[a-z]|z21[ab]?|z22[a-z]?|z23|z24[dp]?|z25|z26|z27r?|z28|z29|z30|z31|z32|z33|z34|z35|z36|z37|z38|z39|z40|z41|z42|z43|z44|z45|z46|z47|z48|z49|z50|z51|z52|z53|z54|z55|z56|z57|z58|z59|z60|z61|z62|z63r|z63|z64|z65|z66|z67|z68|z69|z70|z71|z72|z72b|z73|z74|z75|z75b|z76|z77|z78|z79|z80|z80b|z81|z82|z83|z84|z85|z85b|z86|z87|z88|z89|z90|z91|z92|z93|z94|z95|z96|z97|z98|z99|z100|z101|z102|z103|z104|z105|z106|z107|z108|z109)',ver):raise SystemExit(f'invalid desktop version {ver}')
        interval='236' if ver in ('z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') else '301' if ver in ('z24d','z24p','z25','z26','z27','z27r','z28','z29','z30','z31','z32','z33','z34','z35','z36','z37','z38','z39','z40','z41','z42','z43','z44','z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') else '351*'
        log,=DIST.glob(f'xnu-var53c37{ver}-auto-startup-ram2c-container-t{interval}.log')
        data[ver]=inspect(log)
    target=DIST/('desktop-'+sys.argv[-1]+'-review')
    target.with_suffix('.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    extra=''
    if write_view(target.with_suffix('.html'),data):
        extra=f'\n[逐帧时序图]({target.name}.html)可切换手势并查看单帧用时。\n'
    target.with_suffix('.md').write_text(report(data)+extra,encoding='utf8')
    print(target)
