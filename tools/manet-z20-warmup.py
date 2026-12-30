"""Open the prime window on service + presenter readiness, retaining the touch deadline."""
from pathlib import Path
from hashlib import sha256
import subprocess as sp

work=Path.home()/'manet-build/var53c37z20-clean'
if Path.cwd()!=work:
    raise SystemExit('requires private z20 tree')

def change(name,digest,edits):
    path=Path('hk/drivers/board')/name
    base=Path('../var53c37z18a-clean')/path
    before=base.read_bytes()
    if sha256(before).hexdigest()!=digest:
        raise ValueError(name)
    new=before.decode()
    for old,repl in edits:
        if new.count(old)!=1:
            raise ValueError((name,old))
        new=new.replace(old,repl)
    if path.read_bytes() not in (before,new.encode()):
        raise ValueError('unrecognized local edits')
    path.write_text(new)
    print(name,sha256(new.encode()).hexdigest(),flush=True)
    return new

source=change('goodix.c','ce6d8356a29bd3b14511cac3ac3bb0b6a11a8ffb47d41fe4897a6d72346a1ed0',[
    ('if (!ready || ms+100<due) return Z15B_WAIT;', 'if (!ready) return Z15B_WAIT;'),
    ('if(ms>=due37)due37=ms+100;', '''if(ms>=due37)due37=ms+100;
                printf("manet-z20: ready prime plan=%u ms=%u due=%u\\n",planned37,ms,due37);'''),
])
service=change('manet-var53c23-batches.h','f276b9d266b26efb115629d1950e1b0bb678626a8f172d2ffc98b659b602f23e',[
    ('if (!phase4a || (phase4a==1 && !__atomic_load_n(&manet_z4a_prime,__ATOMIC_ACQUIRE))) return 0;',
     '''if (!phase4a || (phase4a==1 &&
        (!__atomic_load_n(&manet_z4a_prime,__ATOMIC_ACQUIRE) ||
         __atomic_load_n(&v_request,__ATOMIC_ACQUIRE)))) return 0;'''),
])

action=source[source.index('enum z15b_action {'):source.index('extern unsigned manet_link27,manet_reader37;')]
gate=service[service.index('    if (!phase4a ||'):service.index('#endif',service.index('    if (!phase4a ||'))]
test='#include <assert.h>\n'+action+'''
static unsigned candidate(unsigned phase4a,unsigned manet_z4a_prime,unsigned v_request){
'''+gate+'''
    return 1;
}
int main(void) {
    for(unsigned ms=241000;ms<246000;ms++)
    for(unsigned ready=0;ready<2;ready++)
    for(unsigned prime=0;prime<2;prime++)
    for(unsigned shown=0;shown<2;shown++){
        enum z15b_action a=z15b_action(ms,244000,244000,ready,prime,shown);
        if(ms>=245500)assert(a==Z15B_TIMEOUT);
        else if(!ready)assert(a==Z15B_WAIT);
        else if(!prime)assert(a==Z15B_PRIME);
        else assert(a==((shown && ms>=244000)?Z15B_DOWN:Z15B_WAIT));
    }
    assert(!candidate(0,1,0) && !candidate(1,0,0));
    assert(candidate(1,1,0) && !candidate(1,1,1));
    for(unsigned p=2;p<=9;p++)assert(candidate(p,1,4));
    // z19a: both ready by 243077 ms, last live swap at about 243320 ms.
    assert(z15b_action(243080,244000,244000,1,0,0)==Z15B_PRIME);
    assert(z15b_action(244000,244000,244000,1,1,0)==Z15B_WAIT);
}
'''
Path('warmup.c').write_text(test)
for cc in ['gcc','clang-21']:
    sp.run([cc,'-std=c11','-Wall','-Werror','warmup.c','-o','warmup-'+cc],check=True)
    sp.run(['./warmup-'+cc],check=True)
    print(cc,'40000 decisions and single-prime gate passed')
