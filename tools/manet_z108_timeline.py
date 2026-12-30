"""Plot only the time between acknowledged large writes, not estimated FPS."""
from pathlib import Path
from html import escape
import json
import math


def plot(series):
    # Keep the x scale identical for every row. First and last spans do not
    # bracket two large receipts, so they do not belong to a duration bucket.
    if len(series)!=2 or any(not item['verified'] for _,item in series):
        raise ValueError('two verified gestures required')
    limit=100000*math.ceil(max(w['held_us'] for _,item in series
                                  for w in item['phases'].values())/100000)
    start=162
    unit=790/limit
    ink='#142e49'
    gray='#496278'
    colors=('#c2d0e1','#087c70','#d29325','#c5485b')
    b=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1220 570" width="1220" height="570" role="img">',
       '<title>从按下到松手的大面积写入间隔</title>',
       '<desc>只比较驱动确认写入。每个彩色区间由两次相邻的大面积写入回执界定。</desc>',
       '<rect width="1220" height="570" fill="#f7f9fc"/>',
       '<g font-family="Microsoft YaHei UI, PingFang SC, Noto Sans CJK SC, sans-serif">']
    def label(x,y,s,size=15,color=ink,bold=400,align='start'):
        b.append(f'<text x="{x:.2f}" y="{y}" font-size="{size}" fill="{color}" font-weight="{bold}" text-anchor="{align}">{escape(str(s))}</text>')
    def bar(x,y,w,h,c,tip=''):
        b.append(f'<rect x="{x:.3f}" y="{y}" width="{w:.3f}" height="{h}" fill="{c}"><title>{escape(tip)}</title></rect>')
    label(36,46,'从按下到松手，大面积更新之间隔了多久？',26,bold=700)
    label(36,77,'横轴从按下时起算，单位为毫秒。每个色块代表两次相邻回执的间隔，越宽说明等待越久。',16,gray)
    for x,name,c in zip([36,280,486,710],['首次大面积更新前','≤ 16.67 ms','16.67 至 33.33 ms','> 33.33 ms'],colors):
        bar(x,101,18,14,c)
        label(x+26,114,name)
    label(1014,148,'首次完成',14,gray,600,'middle')
    label(1135,148,'间隔中位数',14,gray,600,'middle')
    for t in range(0,limit+1,100000):
        x=start+t*unit
        bar(x,160,1,329,'#dce4ed')
        label(x,148,t//1000,14,gray,400,'middle')
    for i,(key,name) in enumerate((('4','左滑'),('6','右滑'),('8','右上角下拉'))):
        y=163+114*i
        label(36,y+13,name,16,ink,600)
        for j,(version,a) in enumerate(series):
            w=a['phases'][key]
            row=y+22+35*j
            label(148,row+17,version,15,ink,600,'end')
            end=w['held_us']
            pos=w['first_large_us']
            stamps=[u['first_us'] for u in w['updates'] if u['large']]
            gaps=w['intervals_us']
            if not (0<pos==stamps[0] and stamps[-1]<end and
                    gaps==[v-u for u,v in zip(stamps,stamps[1:])] and all(v>0 for v in gaps)):
                raise ValueError('receipt order')
            bar(start,row,end*unit,23,'#e7edf4')
            bar(start,row,pos*unit,23,colors[0])
            for dt in gaps:
                color=colors[1 if dt<=16667 else 2 if dt<=33333 else 3]
                bar(start+pos*unit,row,unit*dt,23,color,f'{pos/1000:.2f} → {(pos+dt)/1000:.2f} ms，间隔 {dt/1000:.2f} ms')
                bar(start+pos*unit,row,min(1,unit*dt/2),23,'white')
                pos+=dt
            bar(start+end*unit,row-2,1.5,27,gray,'松手')
            for x,value in ((1014,w['first_large_us']),(1135,w['median_us'])):
                label(x,row+17,f'{value/1000:.2f} ms',15,ink,600 if j else 400,'middle')
    label(36,525,'竖线表示松手，浅灰尾段为上次更新至松手。色块仅统计手势内至少写入 100 万像素的驱动回执。',14,gray)
    label(36,549,'下拉从首次展示事件结束后的绘制开始统计。回执可能包含重复内容，无法推算屏幕实际帧率。',14,gray)
    return '\n'.join(b+['</g></svg>'])+'\n'


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    series=[(v,json.loads((root/(v+'-receipts.json')).read_text(encoding='utf8'))) for v in ('z107','z108')]
    svg=plot(series)
    (root/'docs/MANET-DESKTOP-Z108.svg').write_text(svg,encoding='utf8')
