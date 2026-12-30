"""Generate the z23 touch and SpringBoard display-link integration in memory."""
from pathlib import Path

TOOLS=Path(__file__).resolve().parent

def apply(parts):
    display=parts['display.c'].decode('utf-8')
    def one(old,new):
        nonlocal display
        if display.count(old)!=1:
            raise ValueError('unexpected z23 touch integration point '+repr(old[:64]))
        display=display.replace(old,new)

    one('#include "manet-z16e-link.inc"\n#include "manet-z16f-link.inc"',
        '#include "manet-z23-link.inc"')
    one('if(!strcmp(nameL,"sb")){ze_listen();zf_listen();}',
        'if(!strcmp(nameL,"sb"))z23_listen();')
    one('    unsigned live37=0,discard37=0;', '''    unsigned live37=0,discard37=0;
    struct z23_contacts z23_contacts={0};''')
    one('static void zf_prepare_drag(void *);',
        '#include "manet-z23-link-input.inc"\nstatic void zf_prepare_drag(void *);')
    one('            live37=0;', '''            live37=0;
            z23_release_contacts(&z23_contacts);''')
    # Send feedback only after the virtual input service accepted the
    # contact. Its delivery timestamps stay independent of link requests.
    one('send_touch_locked(screen, &t, read_at);','''unsigned before23=downE+moveE+upE;
            send_touch_locked(screen, &t, read_at);''')
    one('''            bool first16e=t.finger==9 && t.type==HAKIOS_TOUCH_DOWN && downE==1 &&
                __atomic_load_n(&zd_events[0].valid,__ATOMIC_ACQUIRE);''',
        '''            bool delivered23=before23!=(downE+moveE+upE);''')
    one('if(first16e)notify_post("org.manet.gesture16e");',
        '''if(delivered23 || t.type==HAKIOS_TOUCH_UP)
                z23_contact(&z23_contacts,t.type,t.finger,micros(read_at));''')
    for name in ('manet-z23-link.inc','manet-z23-link-input.inc','manet-z23-link-state.inc'):
        data=(TOOLS/name).read_bytes()
        if name in parts and parts[name]!=data:
            raise ValueError('conflicting z23 link header '+name)
        parts[name]=data
    parts['display.c']=display.encode('utf-8')

