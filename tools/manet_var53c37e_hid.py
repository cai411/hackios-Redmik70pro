"""Independent reader counters for the c37e automatic test."""
def ack(src):
    def sub(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    sub("static unsigned direct_event_posts;",r"""static unsigned direct_event_posts;
#include <sys/ioctl.h>
typedef unsigned touch_stats37[12];
static unsigned downE,moveE,upE,failE;
""")
    sub("static unsigned failures36;", """static unsigned failures36;
        if(read_at){
            if(!ok)failE++;
            else if(t->type==HAKIOS_TOUCH_DOWN)downE++;
            else if(t->type==HAKIOS_TOUCH_MOVE)moveE++;
            else if(t->type==HAKIOS_TOUCH_UP)upE++;
        }""")
    for tag in ["expired37","route37"]:
        key='say("manet-c30: '+tag
        a=src.index(key)
        b=src.index(';',a)+1
        sub(src[a:b],r"""{
                    touch_stats37 counts={raw37,merged37,discard37,wake37,sent37,
                        downE,moveE,upE,failE,live37,late37,(unsigned)micros(peak37)};
                    if(ioctl(device,_IOW('H',37,touch_stats37),counts)<0)
                        say("manet-c30: ack_error=%d\n",errno);
                    """+src[a:b]+"\n                }")
    return src
