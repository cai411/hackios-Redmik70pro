"""Largest fully covered rectangle containing actual alpha overlap."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z34-user.py'))
base=prior['base']
stage=tools.parent/'out/z35-parts'
library=stage/'libhakios26.dylib'
library_pin='164ab602f351a44c1a3b1ff875bb729dd6b620962739807816e0993857561438'
def inputs():
    parts=prior['inputs']()
    name='manet-z33-rect.inc'
    def edit(key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    edit('unsigned heights[52]={0},best=0;', 'unsigned heights[52]={0},last_mix[52]={0},best=0;')
    edit('            unsigned x=j;', '''            if(h){
                unsigned off=y*CA23_PITCH+j*16;
                if(c23_overlap(c32_work.f+off,c32_work.b+off,16))last_mix[j]=y+1;
            }else last_mix[j]=0;
            unsigned x=j;''')
    edit('                if(rows>=2 && area>best){','''                if(rows>=2 && area>best){
                    unsigned col=x;
                    while(col<j && last_mix[col]<=y+1-rows)col++;
                    if(col==j)continue;''')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

