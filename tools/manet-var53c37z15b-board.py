"""Order the capture window after ticket 4, and automatic DOWN after panel readback."""
from hashlib import sha256
from pathlib import Path
import sys

board = Path(sys.argv[1]).resolve()
build = Path.home()/'manet-build'
if board not in (build/f'var53c37{tag}-clean/hk/drivers/board' for tag in ('z15b', 'z16')):
    raise ValueError(board)
old = build/'var53c37z15a-clean/hk/drivers/board'
service = 'manet-var53c19-service.h'
worker = 'manet-var53c20-worker.h'
fb = '../iokit/MiniIOMobileFramebuffer.cpp'
touch = 'goodix.c'
pins = {
    service: '7a949f3c4c1b0e4b2886b4a63c6bdef02b0b4ba59fba157ce0fe6df239dc5b5d',
    worker: '5236228a2d0f03b806cc504304ba7e5c715dd2a9d589db024e4c184b88a209f7',
    touch: '9072a799ebb6c7b1cb1491799cc6c8eceba1960a5f24bd0a9be57e60b31aa863',
    fb: '7c426fb519e56d8da9fa5716f46c2b900d6a8e6522b9428bd7704c022811063e',
}
for name in (*pins, 'input.c', 'log.h', 'manet-var53c1-ring.h', 'manet-var53c22-pair.h',
             'manet-var53c23-batches.h', 'manet-var53c24-inbox.h', 'manet-var53b5y.h',
             'manet_a750.h', 'manet_a750_map.h', '../../arch/arm64/kernel/loader_return.c'):
    data = (board/name).read_bytes()
    if data != (old/name).read_bytes() or (name in pins and sha256(data).hexdigest() != pins[name]):
        raise ValueError(f'z15a baseline mismatch: {name}')
sources = {name: (board/name).read_text() for name in pins}


def edit(name, before, after):
    if sources[name].count(before) != 1:
        raise ValueError((name, before))
    sources[name] = sources[name].replace(before, after)


# The display-link trigger starts the service. Do not expose a capturable
# slot while the worker is still waiting to claim the service.
edit(worker, '    __atomic_store_n(&c25_window,1,__ATOMIC_RELEASE);\n', '')
edit(worker, 'while(c22_now()<limit && c22_state(0)!=3){', 'while(c22_now()<limit){')
edit(worker, '    if(!link27 && c22_state(0)!=3){', '    if(!link27){')
edit(service, '    c19_color=bg;', r'''    c19_color=bg;
#ifndef B53_HOST
    if(ticket==4 && link27 && cold26){
        uint64_t opened=c22_now();
        __atomic_store_n(&c25_window,1,__ATOMIC_RELEASE);
        hakios_say("manet-z15b: window ticket=4 start=%llu open=%llu\n",
            (unsigned long long)cold26,(unsigned long long)opened);
    }
#endif''')

# The display thread never waits for the touch thread. Only a real, accepted
# first job with all 16 panel samples matching can release the gesture.
edit(fb, 'extern "C" unsigned manet_phase37,manet_frames37,manet_link27;',
     'extern "C" unsigned manet_phase37,manet_frames37,manet_link27,manet_z15b_shown;')
edit(fb, '    if (requestV) {\n        unsigned checked=0,mismatch=0;',
     '''    bool warmedZ15b=false;
    if (requestV) {
        unsigned checked=0,mismatch=0;''')
edit(fb, '        IOLog("manet-c30: showV n=',
     '''        warmedZ15b=requestV==1 && appliedV==1 && activeK && phaseX==1 &&
            checked==16 && !mismatch;
        IOLog("manet-c30: showV n=''')
edit(fb, '        prevK=drawn;', '''        if (phase==1 && warmedZ15b)
            __atomic_store_n(&manet_z15b_shown,fSwapsShown,__ATOMIC_RELEASE);
        prevK=drawn;''')

edit(touch, 'unsigned manet_phase37,manet_frames37,manet_z4a_prime;',
     '''unsigned manet_phase37,manet_frames37,manet_z4a_prime,manet_z15b_shown;
extern unsigned manet_z4_status(void);
enum z15b_action { Z15B_WAIT, Z15B_PRIME, Z15B_DOWN, Z15B_TIMEOUT };
static enum z15b_action
z15b_action(unsigned ms,unsigned planned,unsigned due,unsigned ready,unsigned primed,unsigned shown)
{
    if (ms>=planned+1500) return Z15B_TIMEOUT;
    if (!ready || ms+100<due) return Z15B_WAIT;
    if (!primed) return Z15B_PRIME;
    return ms>=due && shown ? Z15B_DOWN : Z15B_WAIT;
}''')
edit(touch, 'unsigned enable37=0,arm37=0,', 'unsigned planned37=0,enable37=0,arm37=0,')
edit(touch, '            if(s.downs || ms+1500>=duration_ms){', r'''            /* Poll only at the existing Goodix cadence. Keep reading physical input. */
            unsigned first37=arm37 && !seq37 && !step37;
            unsigned shown37=__atomic_load_n(&manet_z15b_shown,__ATOMIC_ACQUIRE);
            enum z15b_action action37=first37 ? z15b_action(ms,planned37,due37,manet_z4_status(),
                __atomic_load_n(&manet_z4a_prime,__ATOMIC_ACQUIRE),shown37) : Z15B_WAIT;
            if(s.downs || ms+1500>=duration_ms || action37==Z15B_TIMEOUT){
                if(action37==Z15B_TIMEOUT)
                    printf("manet-z15b: timeout plan=%u ms=%u shown=%u\n",planned37,ms,shown37);''')
edit(touch, '                if(due37<244000)due37=244000;',
     '                if(due37<244000)due37=244000;\n                planned37=due37;')
edit(touch, r'''            }else if(arm37 && !seq37 && !step37 && ms<due37 && ms+100>=due37){
                if(!__atomic_exchange_n(&manet_z4a_prime,1,__ATOMIC_RELEASE))
                    printf("manet-z4a: prime ms=%u due=%u at=%llu\n",ms,due37,(unsigned long long)micros_now());
            }else if(arm37 && ms>=due37){''', r'''            }else if(action37==Z15B_PRIME){
                /* Late worker readiness gets one real lead interval, never a new timeout. */
                if(ms>=due37)due37=ms+100;
                printf("manet-z4a: prime ms=%u due=%u at=%llu\n",ms,due37,(unsigned long long)micros_now());
                __atomic_store_n(&manet_z4a_prime,1,__ATOMIC_RELEASE);
            }else if(arm37 && ms>=due37 && (!first37 || action37==Z15B_DOWN)){
                if(first37)
                    printf("manet-z15b: gate plan=%u due=%u ms=%u shown=%u\n",planned37,due37,ms,shown37);''')

for name, source in sources.items():
    (board/name).write_text(source)
print('z15b: ticket 4 owns capture, first automatic DOWN requires a checked phase-1 panel frame')
