"""Pair the new native plugin with the z66 Metal discovery bundle."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z67-user.py'))
base=prior['base']
rows=prior['rows']
stage=tools.parent/'out/z68-final-parts'
library=stage/'libhakios26.dylib'
library_pin='7f2d08ceb0cb53a503e68e586a8572444d2862b09350d856cda4bb967f0fdd88'
discovery_pin=prior['discovery_pin']
native_pin='326be62678c889c532763eecafa48f12bc9787bf34378a5a41463614b25eb264'
native_bytes=13866046

def inputs():
    parts=prior['inputs']()
    def edit(name,text,replacement):
        parts[name]=base['once'](parts[name],text.encode(),replacement.encode())
    edit('manet-z16f1-ready.inc','ZF1_BYTES=13865982',f'ZF1_BYTES={native_bytes}')
    edit('probe25.m','        id<MTLCommandQueue> q=[d newCommandQueue];',
         """        void (*report)(Log,unsigned)=dlsym(h,"manet_z68_report");
        if(report)report(log,0);
        id<MTLCommandQueue> q=[d newCommandQueue];""")
    edit('probe25.m','        if(q && q.device==d){c64_pipeline(q,"native",log);}',
         """        if(report)report(log,1);
        if(q && q.device==d){c64_pipeline(q,"native",log);}""")
    return parts

if __name__=='__main__':
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:
        base['prepare']()
        for name,src,digest in [
            ('HakiosMetal',prior['stage']/'HakiosMetal',discovery_pin),
            ('NativeAdrenoMetal',tools.parent/'out/z68-native/NativeAdrenoMetal',native_pin)]:
            blob=base['pinned'](src,digest)
            with (stage/name).open('xb') as f: f.write(blob)
    else:raise SystemExit('use --full for offline verification')
