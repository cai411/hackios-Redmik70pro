"""Report validated local-over coverage, queue recovery and gesture pacing."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys,json
from manet_z100_summary import report
from manet_z102_windows import receipts
from manet_z97_pacing import measure

ROOT=Path(__file__).resolve().parents[1]
LABELS={'4':'左滑','6':'右滑','8':'右上角下拉'}


def compare106(runs):
    from manet_z106_audit import analyze,moves
    last=runs['z106']
    result=analyze(ROOT,last)
    sel=result['admission106']
    bands=result['bands106']
    copy=result['copies106']
    batch=result['workers106']
    print('## 下拉输入与大面积更新\n')
    print('|版本|移动事件数|发出间隔中位 ms|投递最慢 ms|首次大面积更新时已投递|大面积更新间隔中位 ms|其中超 33.33 ms|')
    print('|---|---:|---:|---:|---:|---:|---:|')
    for v in ('z103','z104','z105','z106'):
        x=moves(runs[v])
        print(f"|{v}|{x['count']}|{x['post_median_us']/1000:.2f}|{x['delivery_peak_us']/1000:.2f}|{x['before_first_large']}|{x['large_median_us']/1000:.2f}|{x['over33']}/{x['intervals']}|")
    print('\n自动手势的移动事件和驱动更新分开统计。投递时间从事件发出算至输入处理返回，不含后续绘制与显示。一个输入事件可能触发多次更新，多个输入也可能合并。\n')
    print('## 256 像素纹理的实际去向\n')
    print('对横向按原尺寸采样且纵向需要插值的纹理，z106 将三段连续源行横向排在同一块 GPU 输入缓冲区中。每段单独保留底部的下一行。每个输出行先与原始绘制结果核对，复用前再检查两行源像素。\n')
    print(f"符合条件的候选共 {sel['eligible']:,} 次，其中重复出现 {sel['repeated']:,} 次。暂缓其他候选 {sel['deferred']:,} 次。")
    if sel['selected']:
        slot=last['focus95']['slots'][0]
        start=result['slots']['strips']['first0']
        end=start+3*slot['rows']
        slot_audit=result['slots']['audits'][0]
        print(f"首槽使用 {slot['w']}×{slot['h']} 纹理，计划对源行 {start} 至 {end-1} 做纵向插值。三段累计复用 {sum(b['used'] for b in bands):,} 次。首槽核验未通过 {slot_audit['failed']} 次，另有 {slot_audit['patched']} 次由 CPU 修正少量像素后通过。")
    else:
        print('此次没有提交三段合并采样，不能从模拟测试推断设备收益。')
    print('\n|段|与原始绘制对照次数|复用次数|复用像素|源变化拒绝|')
    print('|---|---:|---:|---:|---:|')
    for i,b in enumerate(bands,1):
        print(f"|{i}|{b['checked']:,}|{b['used']:,}|{b['used']*256:,}|{b['stale']:,}|")
    t=last['samplers78']['8']['texture']
    print(f"\n同一行可以多次复用。两个纹理缓存槽合计复用 {t['px']:,} 像素，其中 {t['gpu_only']:,} 像素未经过 CPU 数值修正。CPU 仍负责源验证与复制。")
    print('\n|版本|CPU 快速采样行|原始回退行|采样校验行|新增直接复制行|GPU 纹理复用像素（含其他行宽）|')
    print('|---|---:|---:|---:|---:|---:|')
    for v,counts in result['rows256'].items():
        f=[sum(x[k] for x in counts.values()) for k in ('fast','fallback','checked')]
        copies=copy['copy1']+copy['copy2'] if v=='z106' else 0
        print(f"|{v}|{f[0]:,}|{f[1]:,}|{f[2]:,}|{copies:,}|{runs[v]['samplers78']['8']['texture']['px']:,}|")
    print(f"\n前四个数字仅统计下拉时两类 256 像素宽的纹理行。新复制路径另有 {copy['checks']:,} 次原始绘制核验，异常标记为 {copy['bad']}。直接复制仍由 CPU 执行。不同版本的绘制工作量不同，调用数差异不能直接换算成节省的时间。\n")
    print('## 整屏前景与首次展示\n')
    print(f"实机合并 {batch['spans']:,} 个分段的计数为 {batch['groups']:,} 次汇总，覆盖 {batch['covered']:,} 像素，其中全零 {batch['blank']:,} 像素。汇总只影响计数，仍保留每段的像素和别名检查。\n")
    print('|版本|主事件 ms|事件后至开画 ms|按下至首次事件后更新 ms|该次更新像素|按下至首次大面积更新 ms|整屏候选等待 ms|')
    print('|---|---:|---:|---:|---:|---:|---:|')
    for v in ('z103','z104','z105','z106'):
        d=runs[v]
        pan=d['pan80']
        m=measure(d,'8')
        first=m['all']['first']
        receipt=next(r for r in receipts(d,'8')['updates'] if r['first_us']==first)
        a=d['layers_'+v]['trace101']['attempts']
        wait='、'.join(f"{r['join']/1000:.3f}" for r in a) or '无'
        print(f"|{v}|{pan['event']['wall']/1000:.2f}|{(pan['next_begin']-pan['end'])/1000:.2f}|{first/1000:.2f}|{receipt['pixels']:,}|{m['large']['first']/1000:.2f}|{wait}|")
    print('\n整屏候选等待包含工作线程执行和同步。各版本各测一次，不能单独归因于计数聚合。\n')
    print('本轮校验后回收了 E 盘的 z91 临时镜像，保留源码、编译产物、校验值和测试日志。'
          '[三段采样](../tools/manet-z106-strips.inc) · [直接复制](../tools/manet-z106-copy.py) · [整屏计数](../tools/manet-z106-batch.py) · [核验结果](../z106-audit.json) · [图形测试](../z106-graphics.log)\n')


def compare105(runs):
    from manet_z105_audit import analyze
    versions=('z103','z104','z105')
    last=runs['z105']
    result=analyze(ROOT,'z105',last)
    c=result['admission']
    w=result['properties']
    print('## 第二槽纹理选择与控制中心准备\n')
    print('第一槽存入宽纹理后，第二槽在前 200 ms 优先接收重复出现的短纹理。两次提交仍须间隔至少 33.334 ms。每次复用都检查源像素，首次使用还要逐字节对照原始绘制结果。\n')
    if c['compact']:
        print(f"第二槽在 {c['age']/1000:.2f} ms 时接收了短纹理。")
    elif c['pair']:
        print(f"第二槽在 {c['age']/1000:.2f} ms 时再次选择了同一宽纹理的其他区域。")
    elif not c['held']:
        print('本次下拉首槽没有触发宽纹理预留条件。')
    else:
        print('本次下拉已预留第二槽，未提交第二个纹理任务。')
    print(f"短纹理候选共 {c['probes']} 次，同纹理第二段延后 {c['deferred']} 次。\n")
    print('|版本|槽位|源纹理|行宽|核验行|未通过|源已变|复用行|复用像素|')
    print('|---|---:|---|---:|---:|---:|---:|---:|---:|')
    from manet_z97_pacing import regions,audits
    from manet_z20e_compare import primary, live_transcript, separate_d31
    for v in versions:
        d=runs[v]
        path=ROOT/'dist'/f'xnu-var53c37{v}-auto-startup-ram2c-container-t236.log'
        lines=separate_d31(primary(live_transcript(path.read_text(encoding='utf8',errors='replace'))[0])).splitlines()
        slots=regions(lines,d)
        counts=audits(lines,d,slots)
        for i,s in enumerate(d['focus95']['slots']):
            a=counts[i]
            h=slots['hits']
            print(f"|{v}|{i+1}|{s['w']}×{s['h']}|{s['n']}|{a['checked']}|{a['failed']}|{a['stale']}|{h['uses'+str(i)]}|{h['px'+str(i)]:,}|")
    print('\n短纹理和缩放纹理每行像素数不同。复用像素含少量需要 CPU 修正的颜色分量，不能从复用行数推断帧率。\n')
    print(f"隐藏期间属性更新尝试 {w['tried']} 次，完成 {w['done']} 次，调用耗时 {w['us']/1000:.3f} ms。仅在主线程空闲、目标视图已加载且仍隐藏时尝试。\n")
    print('|版本|首次事件 ms|连接初始化 ms|玻璃布局调用 ms|事件后至开画 ms|首次大面积更新 ms|')
    print('|---|---:|---:|---:|---:|---:|')
    for v in versions:
        d=runs[v]
        pan=d['pan80']
        times=[pan['event']['wall'],d['focus86']['connection']['elapsed'],d['focus86']['glass']['elapsed'],
               pan['next_begin']-pan['end'],measure(d,'8')['large']['first']]
        print('|'+v+'|'+'|'.join(f'{x/1000:.2f}' if x is not None else '无' for x in times)+'|')
    print('\n## 左右滑动的颜色矩阵复用\n')
    print('|方向|z104 冲突后直接计算|z105 转入备用槽|其中直接复用|z105 两槽都忙|核验异常|')
    print('|---|---:|---:|---:|---:|---:|')
    for axis,label in [('95','左滑'),('94','右滑')]:
        m=last['focus'+axis]['matrix']
        e=result['overflow']
        old=runs['z104']['focus'+axis]['matrix']
        print(f"|{label}|{old['busy']:,}|{e['extra'+axis]:,}|{e['hits'+axis]:,}|{m['busy']:,}|{m['bad']}|")
    print('\n备用槽仅在主槽忙时启用。命中需要颜色矩阵和输入像素完整相同。这里计的是 CPU 复用，不计作 GPU 绘制。两轮调用量不同。\n')
    print('## 下拉期间抽样的单次调用均值（微秒）\n')
    print('|版本|纹理采样|蒙版|颜色矩阵|混合|')
    print('|---|---:|---:|---:|---:|')
    for v in versions:
        s=runs[v]['focus93']['8']
        print('|'+v+'|'+'|'.join(f'{s[k]/s[n]:.3f}' if s[n] else '无'
              for k,n in [('tex','tc'),('mask','mc'),('matrix','xc'),('over','bc')])+'|')
    print('\n每八个绑定多边形抽一个，只统计编号为零的工作线程。不同版本的采样内容和数量都可能不同，不能相加估算整帧耗时。\n')
    print('## 连续更新与中间图层混合\n')
    print('|版本|手势|大面积更新|其中区间内有混合完成|间隔超 33.33 ms|间隔超 50 ms|')
    print('|---|---|---:|---:|---:|---:|')
    for v in versions:
        for p,label in LABELS.items():
            rows=[r for r in receipts(runs[v],p)['updates'] if r['large']]
            g=measure(runs[v],p)['large']
            print(f"|{v}|{label}|{len(rows)}|{sum(bool(r['jobs']) for r in rows)}|{g['over33']}/{g['n']}|{g['over50']}/{g['n']}|")
    print('\n每个区间从上一笔驱动回执起算，首笔从按下起算。只统计 816 像素宽的中间图层混合任务。任务在区间内完成不能证明该更新使用了结果。间隔按相邻两次大面积更新计算。\n')
    print('本轮为 E 盘回收了临时 z92 镜像，保留其校验值、源码、编译产物和实机记录。'
          '[选择逻辑](../tools/manet-z105-routing.py) · [缓存核验](../z105-audit.json) · [图形回归](../z105-graphics.log)\n')


def show(version,runs):
    last=runs[version]
    timeline={p:receipts(last,p) for p in LABELS}
    path=ROOT/f'{version}-receipts.json'
    path.write_text(json.dumps(timeline,indent=2),encoding='utf8')
    print(f'# {version} 桌面混合与更新间隔实机复核\n')
    selected=list(last['coverage102'].values())
    area=sum(last['focus90'][p]['applied'] for p in LABELS)
    direct=sum(r['all_gpu'] for r in selected)
    covered=sum(r['rect'] for r in selected)
    jobs=sum(r['jobs'] for r in selected)
    cpu=sum(last['current76'][p]['cpu'] for p in LABELS)
    print(f"左右滑动和下拉共 {jobs} 笔选中的中间图层任务，{covered} 个矩形覆盖完整，{direct} 个矩形全部采用 GPU 混合结果。CPU 将结果复制到中间缓冲区，累计 {area:,} 像素。局部混合路径另有 {cpu:,} 像素由 CPU 回放。桌面尚未实现连续整屏多层 GPU 合成，也未达到稳定 60 帧。\n")
    print('## 60 Hz 帧预算\n')
    print('按驱动确认的大面积更新统计，每笔至少 100 万像素。下拉排除首次展示事件结束前已开画的更新。计数含重复写入，不能换算为面板帧率。\n')
    print('|手势|绘制中位 ms|提交后中位 ms|绘制 ≤16.67 ms|相邻更新间隔 ≤16.67 ms|')
    print('|---|---:|---:|---:|---:|')
    for p,label in LABELS.items():
        m=measure(last,p)
        print(f"|{label}|{m['median']['render']/1000:.2f}|{m['median']['after']/1000:.2f}|{m['render_in_budget']}/{m['n_large']}|{m['large_in_budget']}/{m['large']['n']}|")
    print()
    if version=='z104':
        print('z104 右滑比 z103 快，下拉比 z103 慢。下拉纹理采样复用从 320 行减少到 32 行，大面积绘制中位用时从 45.00 ms 增至 51.32 ms。建议下一轮用相同的纹理和几何参数对照两版，分开测量首次展示处理、采样和蒙版的耗时，核对连续更新间隔。\n')
        print('四个手势 104/104 个事件全部送达，CA23 完成 79/79，CA22 完成 11/11，均无超时。CA24 独立检查中有 25 对输入、30 次精确匹配、0 次完整任务，纹理覆盖未通过。\n')
        print('本轮使用内存引导，已恢复 Android 原槽位 `_a`。[运行日志](../z104-ram.log) · [测试代码](../tools/manet-z104-stack.py) · [离线结果](../z104-graphics.log) · [完整矩形校验](../tools/manet-z102-coverage.inc) · [偏移换算](../tools/manet-z103-bounds.inc) · [缓存恢复](../tools/manet-z104-routing.py)\n')
        print('空间回收涉及 z93、z94、z100 和 z101 的临时 APFS 以及 z102 中断时的传输片段。已保留对应源码、编译产物、摘要和实机记录。z90、z95、z102、z103 和 z104 对照镜像仍可用。\n')
    if version=='z105':compare105(runs)
    if version=='z106':compare106(runs)
    print('## 实际写回的中间图层\n')
    print('下表只统计选入 GPU 队列、写入 828 像素宽中间缓冲区的任务。逐行检查覆盖范围与裁剪后的矩形是否相同。完整矩形允许透明区域跳过或不透明区域直接复制。全矩形采用还要求 GPU 结果覆盖矩形的每个像素。数字按任务累计，同一屏幕位置可能重复参与。\n')
    print('|版本|手势|提交|完整矩形|全矩形采用|采用 GPU 结果的像素|透明重叠像素|重叠最多的矩形|')
    print('|---|---|---:|---:|---:|---:|---:|---|')
    for v in ('z102','z103','z104','z105','z106'):
        if v not in runs:continue
        d=runs[v]
        if d['errors'] or not d['target_accounting']['verified']:raise ValueError(v)
        for p,label in LABELS.items():
            q=d['coverage102'][p]
            u=d['focus90'][p]
            b=q['best']
            best=f"{b['w']}×{b['h']}" if b['task'] else '未核实'
            print(f"|{v}|{label}|{q['jobs']}|{q['rect']}|{q['all_gpu']}|{u['applied']:,}|{u['mixed']:,}|{best}|")
    print('\nz102 左右滑动未按缓冲区原点换算顶点，不能用未核实的矩形数量推断没有 GPU 写回。z103 开始先按裁剪框和原点换算，再核对实写行。')
    for v in ('z103','z104','z105','z106'):
        if v not in runs:continue
        d=runs[v]
        a=d['projection103']
        print(f"\n{v} 左、右滑动分别有 {a['4']['translated']}、{a['6']['translated']} 个矩形通过换算后的逐行检查。{a['rows']:,} 行复制统计合并为 {a['batches']:,} 次汇总，复用混合计数 {a['reuse']:,} 像素。")
    print('\n## 整屏候选与回放\n')
    print('|版本|下拉捕获|前景全零|无须提交|CPU 回放像素|整屏中间层提交|整屏中间层写回|最终多层提交|')
    print('|---|---:|---:|---:|---:|---:|---:|---:|')
    for v in ('z100','z101','z102','z103','z104','z105','z106'):
        if v not in runs:continue
        d=runs[v]
        l=d['layers_'+v]
        u=l['intermediate100']
        tr=l.get('trace101')
        empty=sum(x['blank']==828*1792 for x in tr['attempts']) if tr else '未记录'
        direct=tr['direct'] if tr else '未记录'
        print(f"|{v}|{u['armed']}|{empty}|{direct}|{u['replay']:,}|{u['submitted']}|{u['applied']}|{d['multi']}|")
    print('\n旧版 z100 只在成功写回后统计混合量，原日志无法唯一反推回退分支。全零前景保留背景即可，不记为 GPU 工作。表中的回放仅指该整屏路径，不含其他 CPU 采样、蒙版、直接复制、结果检查或局部混合。')
    q=last['plane72']
    print(f"\n另一条桌面路径提交 {q['issued']} 笔整屏尺寸的请求，实际采用 {q['used']:,} 个像素，确认覆盖整屏 {q['whole']} 次。")
    print('\n## 缓存填充与右滑\n')
    print('z103 第 13 笔异步混合调用耗时 26.299 ms，此后没有新缓存批次。旧规则在首个慢任务后仅允许下拉阶段恢复，且任何新任务都会刷新计时起点。z104 对通过结果审计的慢批次从实际完成时开始计时，冷却 120 ms 后可重新填充。第二次超限、校验失败仍会阻止继续提交。')
    if version in ('z104','z105','z106'):
        a=last['recovery104']
        if a['first']:
            print(f"\n实机在第 {a['slow']} 笔后触发冷却，第 {a['first']} 笔恢复填充，间隔 {a['delay']/1000:.2f} ms。恢复后上滑与左右滑动组共 {a['early']} 批，下拉组 {a['down']} 批。")
        elif not a['slow']:
            print('\n本次实机未触发符合恢复条件的慢批次。恢复逻辑已用 26.299 ms 的离线复现核对，实机触发仍待验证。')
        else:
            print(f"\n第 {a['slow']} 笔触发冷却，后续没有确认的缓存填充批次。")
    print('\n|版本|缓存批次|缓存复用像素|下拉命中|右滑大面积绘制中位 ms|其中绘制 ≤16.67 ms|')
    print('|---|---:|---:|---:|---:|---:|')
    for v in ('z100','z101','z102','z103','z104','z105','z106'):
        if v not in runs:continue
        d=runs[v]
        a=d['layers_'+v]['variable_spans']
        r=measure(d,'6')
        print(f"|{v}|{d['target_accounting']['packed']}|{a['pixels']:,}|{a['down']}|{r['median']['render']/1000:.2f}|{r['render_in_budget']}/{r['n_large']}|")
    print('\n批次和复用像素为整次测试累计。各版仅一次实测，不能从版本差异断定单一原因。')
    print(f"\n## {version} 下拉时间线\n")
    pan=last['pan80']
    print(f"首次展示事件处理 {pan['event']['wall']/1000:.2f} ms，结束后又过 {(pan['next_begin']-pan['end'])/1000:.2f} ms 才开始下一次绘制。连接模块初始化 {last['focus86']['connection']['elapsed']/1000:.2f} ms，玻璃布局 {last['focus86']['glass']['elapsed']/1000:.2f} ms。测量可能嵌套，不可直接相加。")
    print(f"\n[分段明细](../{version}-receipts.json)按相邻驱动回执统计 816 像素宽混合调用重叠时长，首笔从按下起算。并行工作可能重叠，不能把调用时间直接从绘制耗时中扣除。\n")
    print('|驱动记录|按下后完成 ms|间隔 ms|绘制 ms|提交后 ms|区间内混合调用 ms|')
    print('|---|---:|---:|---:|---:|---:|')
    for r in timeline['8']['updates']:
        print('|'+str(r['frame'])+'|'+'|'.join(f"{r[k]/1000:.2f}" for k in ('first_us','delta_us','render_us','after_us','call_us'))+'|')
    print()
    report(version)

if __name__=='__main__':
    version=sys.argv[1]
    if version not in ('z103','z104','z105','z106'):raise SystemExit('expected z103 through z106')
    runs=json.loads((ROOT/'dist'/f'{version}-comparison.json').read_text(encoding='utf8'))
    out=StringIO()
    with redirect_stdout(out):show(version,runs)
    (ROOT/'docs'/f'MANET-DESKTOP-{version.upper()}.md').write_text(out.getvalue(),encoding='utf8')
