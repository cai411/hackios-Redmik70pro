"""Exercise the actual c37c event filter from the generated Darwin source."""
from pathlib import Path
import tempfile,subprocess
s=Path('tmp/libsrc/inject26.var53c37c-ready.c').read_text()
body=s[s.index('static bool accept37('):s.index('static void *\ninput_thread(')]
code="""#include <stdbool.h>
#include <stdint.h>
#include <assert.h>
#define MAX_FINGERS 10
#define HAKIOS_TOUCH_DOWN 1
#define HAKIOS_TOUCH_MOVE 2
#define HAKIOS_TOUCH_UP 3
"""+body+"""
int main(void){
 unsigned mask=0;
 assert(!accept37(1,0,42,0,0,&mask));
 assert(!accept37(1,0,41,42,0,&mask));
 assert(!accept37(2,0,43,42,0,&mask));
 assert(!accept37(3,0,44,42,0,&mask));
 assert(!accept37(1,0,43,42,250001,&mask));
 assert(!accept37(1,10,43,42,1,&mask));
 assert(accept37(1,9,43,42,250000,&mask));
 assert(!accept37(1,9,43,42,0,&mask));
 assert(accept37(1,0,43,42,1,&mask));
 assert(!accept37(2,9,45,42,999999,&mask));
 assert(accept37(2,0,46,42,1,&mask));
 assert(accept37(3,9,47,42,999999,&mask) && mask==1);
 assert(accept37(3,0,48,42,0,&mask) && !mask);
 assert(!accept37(3,0,48,42,0,&mask));
}
"""
with tempfile.TemporaryDirectory() as d:
    f=Path(d)/'test.c'
    f.write_text(code)
    for cc in ['gcc','clang-21']:
        subprocess.run([cc,'-O2','-Wall','-Werror',str(f),'-o',d+'/test'],check=True)
        subprocess.run([d+'/test'],check=True)
        print(cc,'14 gesture checks passed')
