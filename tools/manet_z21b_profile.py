"""Validate z21b drag samples against the two independently recorded CA bin sets."""
from pathlib import Path
import hashlib,json,re
from manet_var53c37z16e_log import rows as sampler
from manet_var53c37z16f_log import kernels
from manet_var53c37z20d_log import primary,live_transcript

DIST=Path(__file__).resolve().parents[1]/'dist'
NAMES=('BGRA 投影采样','BGRA 内部采样','BGRA 边缘采样','A8 内部采样','A8 边缘采样',
       '颜色矩阵','256 像素行混合','半精度采样','圆角矩形遮罩','超椭圆遮罩','可变宽度行混合')
PREFIX='manet-z21b: '

def checked_records(text,tag,fields,n):
    prefix=PREFIX+tag+' '
    pattern='^'+re.escape(prefix)+' '.join([r'([0-9]{1,20})']*fields)+r'\r?$'
    parsed=[tuple(map(int,q)) for q in re.findall(pattern,text,re.M)]
    if len(parsed)!=n or text.count(prefix)!=n:
        raise ValueError('invalid '+tag+' count or fields')
    return parsed

def decode(text,expected,eligible):
    assigned,used,num,den,armed,packed=checked_records(text,'totals',6,1)[0]
    if (not 0<used<=min(assigned,32) or assigned>0xffffffff or
        not 0<num<=0xffffffff or not 0<den<=0xffffffff or armed>1024 or packed>1):
        raise ValueError('worker or timebase totals')
    bins=checked_records(text,'drag',5,len(NAMES))
    if text.count(PREFIX)!=1+len(NAMES):
        raise ValueError('unknown profiling row')
    ops=[]
    for k,(key,calls,samples,ticks,peak) in enumerate(bins):
        if (k!=key or not samples<=calls<=0xffffffff or ticks>2**64-1 or
            not peak<=ticks<=samples*peak or (samples==1 and ticks!=peak) or
            (calls>4096 and not calls/128<=samples<=calls/32)):
            raise ValueError(f'invalid drag measurement {k}')
        if (k!=6 and expected[k]!=calls) or (k==6 and not armed<=calls<=eligible):
            raise ValueError(f'counter mismatch {k}')
        # Summed across workers. Samples include timer cost and scheduling.
        # Compare the full mean with the result excluding the largest sample.
        ns=ticks*num/den
        mean=ns/samples if samples else None
        ops.append(dict(kind=k,name=NAMES[k],calls=calls,samples=samples,
                        ticks=ticks,max_ticks=peak,peak_us=peak*num/den/1000,
                        sample_mean_ns=mean,estimated_worker_ms=(mean*calls/1e6 if samples else None),
                        without_max_ms=((ticks-peak)*num/den/(samples-1)*calls/1e6 if samples>1 else None)))
    if not any(q['ticks'] for q in ops):
        raise ValueError('empty timing window')
    return dict(assigned=assigned,active_lanes=used,numer=num,denom=den,armed=armed,packed=bool(packed),
                operations=ops)

def analyze(text):
    a,b=sampler(text),kernels(text)
    for d in (a,b):
        if not d['verified']:raise ValueError(d.get('error','bad reference comparisons'))
    expected=[0]*len(NAMES)
    for record in a['rows']:
        if record['group']==8:expected[record['kind']]+=record['calls']
    for record in b['items']:
        if record['group']==8:expected[7+record['kind']]+=record['calls']
    eligible=re.findall(r'manet-z16f: CA21 user [^\n]*? total=([0-9]+) sampled=',text)
    if len(eligible)!=1:raise ValueError('missing blend totals')
    return decode(text,expected,int(eligible[0]))

def report(path):
    raw=path.read_bytes()
    text=primary(live_transcript(raw.decode('utf8','replace'))[0])
    try:
        data=dict(valid=True,**analyze(text))
    except ValueError as e:
        data=dict(valid=False,error=str(e))
    return dict(source=path.name,sha256=hashlib.sha256(raw).hexdigest(),**data)

def markdown(d):
    if not d['valid']:
        return ['### 下滑时的绘制采样','','分项计时未通过完整性检查，未用于判断耗时。','']
    def show(x):return '—' if x is None else f'{x:.2f}'
    fixed='采用紧凑排列的 NEON 实现' if d['packed'] else '保留原 NEON 实现'
    lines=['### 下滑时的绘制采样','',
           f"共分配 {d['assigned']} 个工作线程编号。按住下滑时，{d['active_lanes']} 个统计槽收到调用。"
           f"固定宽度行混合{fixed}。额外保存了 {d['armed']} 份双层输入供后续三层匹配。",'',
           '各操作约每 64 次抽样一次。按采样均值和调用数估计各线程的累计耗时，包含计时、抢占和同步等待。'
           '多个线程可能同时绘制，不能把这些时间加起来当作单帧耗时。末列剔除最大样本再估计，便于识别偶发长等待带来的影响。','',
           '| 操作 | 调用数 | 样本数 | 样本平均 ns | 最大样本 µs | 估算累计 ms | 去最大样本后 ms |',
           '|---|---:|---:|---:|---:|---:|---:|']
    for q in sorted(d['operations'],key=lambda r:r['estimated_worker_ms'] or 0,reverse=True):
        lines.append(f"| {q['name']} | {q['calls']:,} | {q['samples']:,} | {show(q['sample_mean_ns'])} | "
                     f"{show(q['peak_us'])} | {show(q['estimated_worker_ms'])} | {show(q['without_max_ms'])} |")
    return lines+['']

if __name__=='__main__':
    path=DIST/'xnu-var53c37z21b-auto-startup-ram2c-container-t351.log'
    d=report(path)
    out=DIST/'desktop-z21b-profile.json'
    out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(out,d['valid'],d.get('error',''))
    if not d['valid']:raise SystemExit(1)
