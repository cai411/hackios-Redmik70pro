"""Keep z82 CA22 reuse, restore deferred flushes and profile CC activation."""
from pathlib import Path
import runpy


def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z82-routing.py'))['attach'](parts)
    del parts['manet-z81-cc.inc']
    parts['manet-z83-cc.inc']=(t/'manet-z83-cc.inc').read_bytes()
    key='manet-z60-pacing.inc'
    src=parts[key].decode().replace('manet-z81-cc.inc','manet-z83-cc.inc')
    a=src.index('/* Main thread only. Finish UIKit')
    b=src.index('static uint64_t c81_first',a)
    src=src[:a]+'/* Track the first marked event. Keep transaction delivery asynchronous. */\n'+src[b:]
    a=src.index('    if(c81_return-c81_first<')
    b=src.index('static void c60_event(',a)
    src=src[:a]+'    return 0;\n}\n'+src[b:]
    src=src.replace('static int c81_after_event','static void c81_after_event').replace(
        'c81_return>r->end)return 0;', 'c81_return>r->end)return;').replace(
        '    c81_status=1;\n    return 0;', '    c81_status=1;').replace(
        'if(c81_after_event(r))return;', 'c81_after_event(r);')
    assert src.count('c81_try_flush();')==1
    parts[key]=src.encode()
    return parts
