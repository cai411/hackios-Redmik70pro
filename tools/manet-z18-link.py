"""Reuse the z17 signature and SDK checks, with independent z18 sources and output."""
import runpy,sys
from pathlib import Path
tools=Path(__file__).resolve().parent
here=Path.cwd()
if here!=Path.home()/'manet-build/z18':raise ValueError('wrong work tree')
src=(tools/'manet-z17-smoke.c').read_text()
def replace(a,b):
    global src
    if src.count(a)!=1:raise ValueError(a)
    src=src.replace(a,b)
replace('void z17_probe(Log log)','#include "manet-z18-smoke.inc"\nvoid z17_probe(Log log)')
replace('int ok=0;\n    PFN_vkDestroyDevice', 'int ok=0,transfer=0;\n    PFN_vkDestroyDevice')
replace('if(handle)ok=check_buffer(dev,vkGetDeviceProcAddr,&mem,log);','''if(handle && check_buffer(dev,vkGetDeviceProcAddr,&mem,log))
        ok=transfer=check_transfer(dev,handle,q,vkGetDeviceProcAddr,&mem,log);''')
replace('vk_submit=0\\n",ok,','vk_transfer_verified=%d\\n",ok,')
replace('(unsigned long long)(manet_zf1_now()-begin));','(unsigned long long)(manet_zf1_now()-begin),transfer);')
(here/'z18-smoke.c').write_text(src.replace('manet-z17:','manet-z18:'))
shared=runpy.run_path(str(tools/'manet-z17-link.py'))
shared['client'].__globals__['out']=tools.parent/'out/z18-parts'
(tools.parent/'out/z18-parts').mkdir(exist_ok=True)
if '--client' not in sys.argv:shared['driver']()
if '--driver' not in sys.argv:
    import subprocess as sp
    original=sp.run
    def compile18(cmd,*args,**kwargs):
        if tools/'manet-z17-smoke.c' in cmd:
            cmd[cmd.index(tools/'manet-z17-smoke.c')]=here/'z18-smoke.c'
        return original(cmd,*args,**kwargs)
    try:
        sp.run=compile18
        shared['client']()
    finally:
        sp.run=original
