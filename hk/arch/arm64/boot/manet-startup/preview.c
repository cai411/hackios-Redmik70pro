/* Browser only. Link with startup.c, never into loader.efi. */
#include "startup.h"

static uint32_t pixels[1440*3200];
static struct startup menu;
static int ready;

uint32_t *preview_open(void)
{
    menu.fb=(struct startup_fb){pixels,sizeof(pixels),1440,3200,1440*4,GOP_RGBX};
    menu.enabled=7;
    menu.ios_badge="USB";
    menu.android_badge="REBOOT";
    menu.loader="manet    -    RAM startup 1";
    menu.kernel="iOS requires a USB transfer from the host";
    ready=0;
    return startup_open(&menu,0,0)==0?pixels:0;
}
int preview_selection(void) {return menu.choice;}
int preview_step(unsigned key)
{
    if (menu.result!=START_WAIT) return -1;
    if (key==5) {
        ready=!ready;
        startup_update(&menu,ready?"READY":"USB",ready?
            "iOS 27.2 ready in RAM    -    Confirm to start":"iOS requires a USB transfer from the host");
        return ready?5:6;
    }
    enum target result=startup_step(&menu,0,(enum key)key);
    if (result==START_IOS) {
        if (!ready) {
            menu.result=START_WAIT;
            startup_update(&menu,"USB","Waiting for iOS 27.2 over USB    -    Confirm when ready");
            return 7;
        }
        startup_status(&menu,"Starting iOS 27.2","Darwin XNU    -    APFS in RAM");
    } else if (result==START_ANDROID) {
        startup_status(&menu,"Returning to Android","Restarting with the current boot slot");
    } else if (result==START_DIAG) {
        startup_status(&menu,"Fastboot Diagnostics","xnuloader    -    USB commands and logs");
    }
    return result;
}
