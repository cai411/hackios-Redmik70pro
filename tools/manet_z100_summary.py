"""Reconcile the measured interaction window with driver and sampler counters."""
from pathlib import Path
import json,sys
from manet_z97_pacing import measure
ROOT=Path(__file__).resolve().parents[1]

def rows(last,excluded):
    all_runs=json.loads((ROOT/'dist'/f'{last}-comparison.json').read_text(encoding='utf8'))
    versions=['z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109']
    for v in versions[:versions.index(last)+1]:
        data=all_runs[v]
        layers=data['layers_'+v]
        if (data['errors']==['missing verified gesture timing'] and
                data.get('confirmed_only',{}).get('verified') is False):
            from manet_z86_window import check
            diagnostic=check(v,data)
            if diagnostic['verified']:raise ValueError(v)
            excluded.append((v,data['confirmed_only']['unchecked'],diagnostic,layers))
            continue
        if (any((data['errors'],data['checks78'],data['checks79'],
                 data['continuity76']['errors'])) or not data['target_accounting']['verified']):
            raise ValueError('incomplete trace '+v)
        phases=data['timing']['phases']
        rates=[round(phases[p]['held']['rate'],2) for p in '2468']
        windows=[measure(data,p) for p in '468']
        tex=data['samplers78']['8']['texture']
        yield v,rates,windows,tex,layers,data

def report(last):
    excluded=[]
    runs=list(rows(last,excluded))
    print('## 拖动期间驱动确认的更新次数／秒\n')
    print('|版本|上滑|左滑|右滑|下拉|')
    print('|---|---:|---:|---:|---:|')
    for v,rates,*_ in runs:print('|'+v+'|'+'|'.join(f'{r:.2f}' for r in rates)+'|')
    for v,_,_,_,l,_ in runs:
        if l['errors']:print(f"\n{v} 图层核验告警为 {', '.join(l['errors'])}。该版不据此认定完整图层覆盖。")
    for v,frame,diag,l in excluded:
        print(f"\n[{v} 诊断](../{v}-pacing.log) 因首条记录 {frame} 缺失确认，整轮排除在正式对照之外。下拉诊断值 {diag['rates'][-1]} 次／秒。图层核验告警为 {', '.join(l['errors']) or '无'}。")
    print('\n每版各一次。包含局部写入，不能用作面板 FPS。下表的首次大面积更新从手指按下开始计时。下拉仅纳入首次展示事件结束后开始绘制的更新。大面积指驱动记录至少 100 万像素，不代表内容覆盖整屏。\n')
    print('## 下拉时长与间隔（毫秒）\n')
    print('|版本|首次展示事件|首次大面积更新|连续间隔中位数|最长间隔|大面积绘制中位数|提交后中位数|大面积间隔中位数|大面积间隔 ≤16.67 ms|')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for v,_,ws,_,_,d in runs:
        w=ws[2]
        times=[d['pan80']['event']['wall'],w['large']['first'],w['all']['median'],w['all']['peak'],
               w['median']['render'],w['median']['after'],w['large']['median']]
        print('|'+v+'|'+'|'.join(f'{x/1000:.2f}' if x is not None else '无' for x in times)+
              f"|{w['large_in_budget']}/{w['large']['n']}|")
    print('\n## 缓存复用和 GPU 混合\n')
    print('|版本|下拉纹理复用行|复用像素|其中无需 CPU 修正|下拉透明混合像素|下拉连续混合重叠像素|三个手势重叠合计|最终多层提交|')
    print('|---|---:|---:|---:|---:|---:|---:|---:|')
    for v,_,ws,t,l,d in runs:
        print('|'+v+'|'+'|'.join(str(x) for x in (t['uses'],t['px'],t['gpu_only'],d['focus90']['8']['mixed'],
                ws[2]['upstream'],sum(w['upstream'] for w in ws),d['multi']))+'|')
    print('\n重叠按前后两个任务中坐标和背景像素一致的透明混合区域累计，会重复计数。最终多层提交只统计显示路径的确认结果。\n')
    print('## 水平滑动的大面积更新间隔（毫秒）\n')
    print('|版本|左滑中位数|左滑最长|右滑中位数|右滑最长|')
    print('|---|---:|---:|---:|---:|')
    for v,_,ws,*_ in runs:
        print('|'+v+'|'+'|'.join(f"{w['large'][k]/1000:.2f}" if w['large'][k] is not None else '无'
              for w in ws[:2] for k in ('median','peak'))+'|')
    print('\n## 实机日志\n')
    for v,_,ws,t,l,d in runs[3:]:
        a,b=l['kernel_ca22'],l['kernel']
        print(f"- [{v} 回读](../{v}-image.log) · [上机](../{v}-ram.log) · [原始记录](../dist/xnu-var53c37{v}-auto-startup-ram2c-container-t236.log) · [逐帧分析](../{v}-pacing.log) · CA22 完成 {a['done']}/{a['submitted']}，CA23 完成 {b['done']}/{b['submitted']}，合计超时 {a['timeout']+b['timeout']} 次。")

if __name__=='__main__':report(sys.argv[1])
