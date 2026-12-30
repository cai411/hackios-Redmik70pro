"""The first virtual device has no predecessor. Allow bounded creation probes."""
def single(s):
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    sub('#include "board/input.h"', '#include "board/input.h"\n#undef HAKIOS_TOUCH_DEVICE\n#define HAKIOS_TOUCH_DEVICE "/dev/manet-touch"')
    sub('if(count<=0)return 0;', 'if(count<0)return attempts?20:10;')
    sub('if(services<=0)stable=0;\n            else if(lastCount==services','if(lastCount==services')
    sub('if(ready)classify37f(list,round,true);','if(ready && services>0)classify37f(list,round,true);')
    sub('if(!stable || stable<need37f(services,attempts)){','if(!stable || stable<need37f(services,attempts) || micros(mach_absolute_time()-started)>=155000000){')
    sub('if (screen != NULL) {\n\t\tbuttons = make_service',r"""if (screen != NULL) {
        CFArrayRef own=IOHIDEventSystemClientCopyServices(client);
        if(own){classify37f(own,100,true);CFRelease(own);}
		buttons = make_service""")
    return s
