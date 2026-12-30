"""Apply z24 wake telemetry only to the in-memory copy of z23."""
from pathlib import Path

def apply(parts):
    for name in ('manet-z24-link-post.inc','manet-z24-link-log.inc'):
        parts[name]=Path(__file__).with_name(name).read_bytes()
    link='manet-z23-link.inc'
    ready='manet-z16f1-ready.inc'
    def edit(name,old,new):
        src=parts[name].decode()
        if src.count(old)!=1:
            raise ValueError((name,old[:64]))
        parts[name]=src.replace(old,new).encode()
    key='#include "manet-z23-link-input.inc"'
    edit('display.c',key,'#include "manet-z24-link-post.inc"\n'+key)
    edit('display.c','t.type==HAKIOS_TOUCH_UP && upE==3',
         'delivered23 && t.type==HAKIOS_TOUCH_UP && upE>=1 && upE<=3')
    edit('manet-z23-link-state.inc','5500000:850000','8000000:850000')
    edit(link,'static void z23_close(', '#include "manet-z24-link-log.inc"\nstatic void z23_close(')
    src=parts[link].decode()
    start=src.index('    say("manet-z23w: link start=')
    edit(link,src[start:src.index('\n}',start)],'    z24_record(now);')
    edit(link,'    unsigned gen=z23_renew','    z24_arm();\n    unsigned gen=z23_renew')
    edit(link,'if(!link){z23_clock.active=0;', 'if(!link){if(!z24_log.sealed)z24_log.no_link++;z23_clock.active=0;')
    edit(link,'    static int tokens[5];','    static int tokens[5];\n    z24_listen_finish();')
    edit(link,'if(!z23_target)return;', 'if(!z23_target){z24_log.failures|=64;return;}')
    edit(link,'objc_disposeClassPair(z23_target);','z24_log.failures|=128;objc_disposeClassPair(z23_target);')
    edit(link,'    say("manet-z23w: listener_failures=', '    z24_log.failures|=failures;\n    say("manet-z23w: listener_failures=')
    for i,(name,key) in enumerate([(ready,'warm16f'),(link,'drag16f')]+
            [('manet-z23-link-input.inc',k+'23') for k in ('down','move','up')]):
        edit(name,f'notify_post("org.manet.{key}")',f'z24_post({i},"org.manet.{key}")')
    edit(ready,'    c23_dump();','    c23_dump();\n    z24_finish();')
