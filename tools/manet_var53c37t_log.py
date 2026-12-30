"""Resolve user IRQ samples and join to consecutive SwapEnd records."""
from bisect import bisect_left
from collections import Counter
from pathlib import Path
import argparse
import subprocess
import json
import re

from manet_sigbus import Cache, cache_symbols
from manet_var53c37r_log import fields
from manet_var53c37s_log import check as previous


def callbacks(s, kernel):
    records = {}
    for line in re.findall(r'callT i=\d+ from=\d+ to=\d+ delta=-?\d+ ticks=\d+', s):
        i, src, dst, delta, ticks = map(int,re.findall(r'-?\d+',line))
        record = src,dst,delta,ticks
        if records.setdefault(i,record) != record:
            raise ValueError('conflicting call records')
    if not records:
        return []
    raw = subprocess.check_output(['wsl.exe','-d','kali-linux','--','llvm-nm-21',kernel],
                                  text=True, encoding='utf-8', errors='replace')
    names = {int(addr,16):name for addr,name in
             re.findall(r'^([0-9a-f]+) \w (\S+)$',raw,re.M)}
    origin, = [addr for addr,name in names.items() if name=='_thread_call_thread']
    groups = Counter((src,dst,names.get(origin+delta,f'unresolved {delta}'))
                     for src,dst,delta,_ in records.values())
    return [dict(source=src,target=dst,callback=name,n=n)
            for (src,dst,name),n in groups.most_common()]


def profile(s, directory, kernel=None):
    report = previous(s)
    if kernel:
        report['callbacks'] = callbacks(s, kernel)
    report['owners'] = sorted(set(re.findall(r'ownerT tid=[^\r\n]+', s)))
    report['sample_counts'] = re.findall(r'countT n=(\d+) step=(\d+)', s)
    slides = {int(v,16) for v in re.findall(r'cacheT base=[0-9a-f]+ slide=([0-9a-f]+)',s)}
    samples = set(re.findall(r'pcT ([2-7]) (\d+) (\d+) ([0-9a-f]+) ([0-9a-f]+)',s))
    report['retained'] = len(samples)
    if len(slides) != 1 or not samples:
        return report
    slide = slides.pop()
    frames = {}
    for line in re.findall(r'desk37 p=[1-7] n=\d+ [^\r\n]*? done=\d+',s):
        row = fields(line)
        frames[row['n']] = row
    ordered = sorted((r['end'],n) for n,r in frames.items())
    times = [t for t,_ in ordered]
    cache = Cache(directory)
    counts = {k:Counter() for k in ('pc','caller','large','large_caller','slow','images')}
    def label(addr):
        name = describe(addr)
        return name.split(' ',1)[-1].split('+0x')[0] if ' ' in name else name

    with cache_symbols(cache) as describe:
        for phase,tid,stamp,pc,lr in samples:
            addr = int(pc,16)-slide
            fn = label(addr)
            caller = label(int(lr,16)-slide-4)
            counts['pc'][fn] += 1
            counts['caller'][caller] += 1
            counts['images'][cache.resolve(addr)[2].split('+')[0] or 'unknown'] += 1
            i = bisect_left(times,int(stamp))
            if not i or i == len(times):
                continue
            n = ordered[i][1]
            x = frames[n]
            if ordered[i-1][1]+1 != n or x['p'] != int(phase):
                continue
            if 1440000 <= x['px'] < 4608000:
                counts['large'][fn] += 1
                counts['large_caller'][caller] += 1
            end = report['end_samples'].get(x['id'])
            if end and end['same'] and end['tid']==int(tid) and end['cpu']>=40000:
                counts['slow'][fn] += 1
    report['hotspots'] = {k:v.most_common() for k,v in counts.items()}
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('log',type=Path)
    parser.add_argument('--cache',type=Path,default=Path('D:/ios/work/image-tree-lcl-candidate-var47/dyldc'))
    parser.add_argument('--kernel', help='Matching kernel image path as seen from WSL')
    args = parser.parse_args()
    print(json.dumps(profile(args.log.read_text(errors='replace'), args.cache,args.kernel),indent=2))
