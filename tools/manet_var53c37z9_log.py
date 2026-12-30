"""Keep the private NativeMetal probe separate from system discovery and desktop tests."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37z6_log import check as baseline
from manet_var53c37z7_log import timing_and_ring
from manet_var53c37z8_log import records


def discovery(s, max_bo_bytes=0):
    report = dict(verified=False)
    try:
        user=records(s,'manet-z9:')
        kernel=records(s,'manet-z8k:')
        report.update(user=user,kernel=kernel)
        device=re.fullmatch(r'device=NMV2MetalDevice registry=(\d+) port_id=(\d+) '
                            r'name=Qualcomm Adreno 750 \(NativeMetal V2\)',user[4] if len(user)>4 else '')
        report['loaded']=user[:2]==['loading','loaded=1 api=1 class=1']
        report['rust_device']=user[2:4]==[
            f'ffi=0 info=0 chip=43051401 gmem=3145728 va=100000000 size=200000 bo={max_bo_bytes}',
            'ffi_closed=1 init']
        report['private_device']=bool(device)
        report['registry_match']=bool(device and 0<int(device[1])<2**64 and device[1]==device[2])
        report['queue']=user[5:6]==['queue=NMV2CommandQueue same=1 submitted=0']
        report['released']=user[6:]==['freed_device=1 freed_queue=1','done']
        report['explicit_retirement']=kernel==['create=1','retire=1 auto=0','create=2','retire=2 auto=0']
        # Check kernel events between the right client checkpoints on one transcript.
        events=[]
        for line in s.splitlines():
            match=re.search(r'manet-(z9|z8k):\s*(.+)',line)
            if not match or re.search(r'\[\s*\d+(?:\.\d+)?\]:\s*$',line[:match.start()]):
                continue
            if match[1]=='z9' or match[2].startswith(('create=','retire=')):
                events.append(match[2].strip())
        report['ordered']=bool(user and kernel and events==[
            *user[:2],*kernel[:1],*user[2:3],*kernel[1:2],*user[3:4],
            *kernel[2:3],*user[4:6],*kernel[3:4],*user[6:]])
        report['verified']=all(report[k] for k in ('loaded','rust_device','private_device',
                              'registry_match','queue','released','explicit_retirement','ordered'))
    except ValueError as exc:
        report['error']=str(exc)
    return report


def check(s, max_bo_bytes=0):
    d=baseline(s)
    d['timing_and_ring_z7']=timing_and_ring(s,d)
    d['private_z9']=discovery(s,max_bo_bytes)
    d['verified_z9']=d['private_z9']['verified']
    return d


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
