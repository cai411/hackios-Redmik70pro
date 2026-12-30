"""Check the exact z23 lease and multi-finger input adapters entirely offline."""
from pathlib import Path
import os,runpy,subprocess,tempfile,unittest

TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
APPLY=runpy.run_path(str(TOOLS/'manet-z23-wake-user.py'))['apply']

HARNESS=r"""
#include <stdint.h>
#include <assert.h>
#include <string.h>
#define MAX_FINGERS 10
enum { HAKIOS_TOUCH_DOWN,HAKIOS_TOUCH_MOVE,HAKIOS_TOUCH_UP };
#include "manet-z23-link-state.inc"
static unsigned count[6];
static struct z23_lease clock23;
static uint64_t stamp;
static int notify_post(const char *name){
    unsigned action=!strcmp(name,"org.manet.down23")?Z23_DOWN:
                    !strcmp(name,"org.manet.move23")?Z23_MOVE:
                    !strcmp(name,"org.manet.up23")?Z23_UP:0;
    assert(action);
    count[action]++;
    assert(z23_renew(&clock23,action,stamp));
    return 0;
}
#include "manet-z23-link-input.inc"
static struct z23_contacts contacts;
static void event(unsigned kind,unsigned finger,uint64_t now){
    stamp=now;
    z23_contact(&contacts,kind,finger,now);
}
int main(void){
    assert(!z23_renew(&clock23,Z23_UP,0));
    assert(!z23_renew(&clock23,6,0));
    unsigned warm=z23_renew(&clock23,Z23_WARM,100);
    assert(warm && !z23_due(&clock23,warm,5500099) && z23_due(&clock23,warm,5500100));
    /* The first four gestures all request a link. Each active drag
     * outlives the initial 800 ms timeout because moves renew the lease. */
    for(unsigned i=0;i<4;i++){
        uint64_t t=2000000ULL*(i+1);
        if(i==3)assert(z23_renew(&clock23,Z23_DRAG,t-400000));
        event(HAKIOS_TOUCH_DOWN,9,t);
        unsigned old=clock23.generation;
        assert(!z23_renew(&clock23,Z23_DRAG,t+1));
        assert(!z23_renew(&clock23,Z23_WARM,t+2));
        for(unsigned j=1;j<=160;j++)event(HAKIOS_TOUCH_MOVE,9,t+10000*j);
        assert(!z23_due(&clock23,warm,t+5500000));
        assert(!z23_due(&clock23,old,t+1600000));
        assert(clock23.active && clock23.until>t+1600000);
        event(HAKIOS_TOUCH_UP,9,t+1600000);
        assert(!clock23.active && !contacts.mask);
        assert(!z23_due(&clock23,clock23.generation,t+1779999));
        assert(z23_due(&clock23,clock23.generation,t+1780000));
    }
    assert(count[Z23_DOWN]==4 && count[Z23_MOVE]==24 && count[Z23_UP]==4);
    /* One real finger must not cancel another, and an UP timer
     * cannot invalidate the next gesture. */
    unsigned old=clock23.generation;
    event(HAKIOS_TOUCH_DOWN,0,9700000);
    assert(!z23_due(&clock23,old,9780000));
    event(HAKIOS_TOUCH_DOWN,1,9800000);
    event(HAKIOS_TOUCH_DOWN,1,9800001);
    event(HAKIOS_TOUCH_UP,0,9900000);
    assert(clock23.active && count[Z23_UP]==4 && contacts.mask==2);
    event(HAKIOS_TOUCH_MOVE,0,10200000);
    event(HAKIOS_TOUCH_MOVE,1,10200001);
    event(HAKIOS_TOUCH_UP,1,10210000);
    event(HAKIOS_TOUCH_UP,1,10210001);
    event(HAKIOS_TOUCH_DOWN,10,10220000);
    event(HAKIOS_TOUCH_DOWN,32,10220001);
    assert(count[Z23_DOWN]==6 && count[Z23_MOVE]==25 && count[Z23_UP]==5);
    event(HAKIOS_TOUCH_DOWN,2,11000000);
    assert(z23_due(&clock23,clock23.generation,11800000));
    z23_release_contacts(&contacts);
    z23_release_contacts(&contacts);
    assert(count[Z23_UP]==6 && !contacts.mask);
    clock23.generation=~0u;
    assert(z23_renew(&clock23,Z23_DOWN,12000000)==1);
    return 0;
}
"""

class TouchWake(unittest.TestCase):
    def test_contacts_and_expiry(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            base=Path(tmp)
            env=dict(os.environ,TMP=tmp,TEMP=tmp,TMPDIR=tmp)
            src=base/'test.c'
            exe=base/'test.exe'
            src.write_text(HARNESS)
            subprocess.run(['clang','-std=c11','-O2','-Wall','-Wextra','-Werror',
                            '-I',TOOLS,src,'-o',exe],env=env,check=True)
            subprocess.run([exe],env=env,check=True)

    def test_integrate(self):
        original=(ROOT/'out/z22d-parts/display.c').read_bytes()
        p={'display.c':original}
        APPLY(p)
        body=p['display.c'].decode()
        self.assertNotIn('first16e',body)
        self.assertNotIn('gesture16e',body)
        self.assertIn('if(!strcmp(nameL,"sb"))z23_listen();',body)
        self.assertEqual(body.count('send_touch_locked(screen, &t, read_at);'),1)
        begin=body.index('unsigned before23=')
        self.assertLess(body.index('pthread_mutex_unlock(&touch_lock);',begin),
                        body.index('z23_contact(&z23_contacts,',begin))
        self.assertNotIn('t.finger==9',body[begin:body.index('z23_contact(&z23_contacts,',begin)])
        for file in ('manet-z23-link.inc','manet-z23-link-state.inc','manet-z23-link-input.inc'):
            self.assertEqual(p[file],(TOOLS/file).read_bytes())
        with self.assertRaises(ValueError):APPLY(p)
        with self.assertRaises(ValueError):APPLY({'display.c':original,'manet-z23-link.inc':b'changed'})

    def test_cross_compile(self):
        sdk=Path('D:/ios/work/sdk/iPhoneOS27.2.sdk')
        if not sdk.exists():self.skipTest('local iOS SDK absent')
        stage=ROOT/'out/z22d-parts'
        p={'display.c':(stage/'display.c').read_bytes()}
        APPLY(p)
        subprocess.run(['clang','-fsyntax-only','-target','arm64e-apple-ios27.2',
                        '-isysroot',sdk,'-ffp-contract=off','-fblocks',
                        '-I',stage,'-I',TOOLS,'-I',ROOT/'tmp/libsrc','-x','c','-'],
                       input=p['display.c'],cwd=ROOT,check=True)

if __name__=='__main__':unittest.main()
