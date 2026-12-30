"""Reuse z85 timing and routing with scoped connectivity and glass work."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z85-routing.py'))['attach'](parts)
    src=parts.pop('manet-z85-cc.inc').decode()
    def edit(old,new):
        nonlocal src
        if src.count(old)!=1:raise ValueError(old)
        src=src.replace(old,new)
    edit('static void c80_walk(', '#include "manet-z86-focus.inc"\nstatic void c80_walk(')
    edit('    c80_controllers++;','    c80_controllers++;\n    c86_buttons(vc,deadline);')
    edit('    c84_op23_orig(obj,cmd);', '''    if(c84_root && c86_target(1,c85_interactive,c85_phase,c60_closed,
                              object_getClass(obj)==c86_glass,c86_inside))
        c86_layout_glass(obj,cmd,c84_op23_orig);
    else c84_op23_orig(obj,cmd);''')
    edit('    c79_observe();','    c79_observe();\n            c86_observe();')
    edit('static void c79_report(void){','static void c79_report(void){\n    c86_report();')
    parts['manet-z86-cc.inc']=src.encode()
    parts['manet-z86-focus.inc']=(t/'manet-z86-focus.inc').read_bytes()
    parts['probe25.m']+=b'''
void manet_z86_finally(void (^body)(void),void (^cleanup)(void)){
    @try { body(); }
    @finally { cleanup(); }
}
'''
    key='manet-z60-pacing.inc'
    parts[key]=parts[key].replace(b'manet-z85-cc.inc',b'manet-z86-cc.inc')
    return parts
