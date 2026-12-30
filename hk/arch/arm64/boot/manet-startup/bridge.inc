/* Optional manet RAM profile. Included by loader.c after USB and before commands.
 * This profile requires the host to stage XNUP and the complete APFS container.
 * No slot selection, persistent variables or boot partition services. */
#include "startup.h"

#ifndef MANET_STARTUP_TEST
static uint64_t manet_ticks(void) { return READ_SYSREG(CNTVCT_EL0); }
static uint64_t manet_freq(void) { return READ_SYSREG(CNTFRQ_EL0); }

/* The local Mu build maps both display and peripheral regions 1:1 at EL1.
 * Probe the actual page translations before using any physical aperture. */
static int manet_mapped(uint64_t start,uint64_t length,int write)
{
    if (!length || start>UINT64_MAX-length || READ_SYSREG(CurrentEL)!=4) return 0;
    uint64_t old=READ_SYSREG(PAR_EL1);
    int ok=1;
    for (uint64_t p=start&~4095ULL;p<start+length;p+=4096) {
        if (write) __asm__ volatile("at s1e1w, %0; isb" :: "r"(p) : "memory");
        else __asm__ volatile("at s1e1r, %0; isb" :: "r"(p) : "memory");
        uint64_t par=READ_SYSREG(PAR_EL1);
        if ((par&1) || (par&0x0000fffffffff000ULL)!=p) { ok=0; break; }
    }
    __asm__ volatile("msr par_el1, %0; isb" :: "r"(old) : "memory");
    return ok;
}

static uint32_t manet_read32(uintptr_t addr)
{
    uint32_t value=*(volatile uint32_t *)addr;
    __asm__ volatile("dmb sy" ::: "memory");
    return value;
}

static void manet_observe(uintptr_t channel,uint32_t request)
{
    *(volatile uint32_t *)channel=request;
    __asm__ volatile("dsb sy" ::: "memory");
}
#endif
#include "keys.h"

#define MANET_APFS_BYTES 4675903488ULL /* iOS 27.2, 24B119, local container */
static struct {
    struct startup menu;
    struct manet_keys keys;
    int active,keys_ok,have_xnu,ready,departed;
    uint64_t last_pet,last_timer;
} manet;

static uint64_t manet_ms(void)
{
    uint64_t freq=manet_freq();
    return freq>=1000 ? manet_ticks()/(freq/1000) : 0;
}

/* Keep the firmware timer nonzero, including on slow USB transfers. The
 * independent Haven watchdog and its host silence limit stay in effect. */
static void manet_renew_timer(void)
{
    if (BS->set_watchdog_timer)
        BS->set_watchdog_timer(600,0x10001,0,NULL);
    manet.last_timer=manet_ms();
}

static int manet_frame(struct startup_fb *fb)
{
    if (!PLAT || !str_eq(PLAT->name,"manet") || !GOP || !GOP->mode) return 0;
    const efi_gop_mode *mode=GOP->mode;
    const efi_gop_mode_info *i=mode->info;
    if (!i || mode->info_size<sizeof(*i) || !mode->fb_base || mode->fb_base!=PLAT->fb_base ||
        i->width!=1440 || i->height!=3200 || i->pixels_per_scanline<1440 ||
        i->pixels_per_scanline>16384 || i->pixel_format>1) return 0;
    uint64_t size=(uint64_t)i->pixels_per_scanline*4*i->height;
    if (size>mode->fb_size || size>0x02b00000 || !manet_mapped(mode->fb_base,size,1)) return 0;
    *fb=(struct startup_fb){(volatile uint32_t *)(uintptr_t)mode->fb_base,size,i->width,i->height,
        i->pixels_per_scanline*4,i->pixel_format==0?GOP_RGBX:GOP_BGRX};
    return 1;
}

static void manet_clean(unsigned top,unsigned bottom)
{
    struct startup_fb *fb=&manet.menu.fb;
    uint64_t base=(uintptr_t)fb->pixels;
    clean_dcache(base+(uint64_t)top*fb->stride_bytes,base+(uint64_t)bottom*fb->stride_bytes);
}

static const char *manet_controls(void)
{
    return manet.keys_ok ? "Volume Keys: Select Target    -    Power Key: Confirm" :
        "USB controls    -    fastboot oem startup up / down / power";
}

static const char *manet_hint(void)
{
    if (manet.ready) return "iOS 27.2 ready in RAM    -    Confirm to start";
    if (manet.have_xnu) return "XNU received    -    Waiting for the APFS system";
    return "iOS requires a USB transfer from the host";
}

static void manet_update(void)
{
    if (!manet.active) return;
    manet.menu.controls=manet_controls();
    startup_update(&manet.menu,manet.ready?"READY":"USB",manet_hint());
    manet_clean(800,2100);
}

static void manet_exit(const char *title,const char *hint)
{
    if (!manet.active) return;
    startup_status(&manet.menu,title,hint);
    manet_clean(0,3200);
    manet.active=0;
}

static void manet_open(void)
{
    if (manet.departed || !USB || manet_freq()<1000 || !manet_frame(&manet.menu.fb)) return;
    screen_quiet=1;
    memset(&manet.keys,0,sizeof(manet.keys));
    manet.keys_ok=manet_find_keys(&manet.keys);
    manet.menu.controls=manet_controls();
#ifdef MANET_KEY_896
    manet.menu.loader="manet    -    RAM startup 2c";
#elif defined(MANET_KEY_TRACE)
    manet.menu.loader="manet    -    RAM startup 2b";
#elif defined(MANET_STARTUP_FV)
    manet.menu.loader="manet    -    RAM startup 2";
#else
    manet.menu.loader="manet    -    RAM startup 1";
#endif
    manet.menu.kernel=manet_hint();
    manet.menu.ios_badge=manet.ready?"READY":"USB";
    manet.menu.android_badge="REBOOT";
    manet.menu.enabled=5u | (ST->rt && ST->rt->reset_system ? 2u:0u);
    if (startup_open(&manet.menu,manet_ms(),0)!=0) return;
    manet.active=1;
    manet_clean(0,3200);
    print("manet-startup: 1440x3200 stride=%d keys=%s manual\n",
          (uint64_t)manet.menu.fb.stride_bytes,manet.keys_ok?"pmic":"usb");
}

/* Only accept an entire XNUP received this session, without an alternate
 * root, UFS request, preplaced image, forced window or checkpoint. */
static int manet_payload(uint64_t bytes)
{
    const struct payload_header *ph=(const struct payload_header *)(uintptr_t)PAYLOAD_BASE;
    struct payload_info pi;
    struct identity_view id;
    uint64_t lo,hi,pc;
    if (bytes<sizeof(*ph) || bytes>PAYLOAD_MAX_SIZE || ph->size!=bytes-sizeof(*ph) ||
        !parse_payload(&pi,0) || !pi.kernel || !pi.kernel_size || pi.ramdisk ||
        pi.forced_base || pi.resident_rd || pi.checkpoint || pi.usb_mode ||
        !kernel_layout(pi.kernel,pi.kernel_size,&lo,&hi,&pc) || !pc ||
        pi.identity_size>IDENTITY_MOST || !identity_from_blob(pi.identity,pi.identity_size,&id) ||
        !str_eq(id.platform,"t8030") || id.width!=828 || id.height!=1792 || id.scale!=2) return 0;
    int md=0;
    for (const char *c=pi.cmdline;*c;c++) {
        if (c!=pi.cmdline && c[-1]!=' ') continue;
        if (starts_with(c,"ufs")) return 0;
        if (starts_with(c,"rd=")) {
            if (!starts_with(c,"rd=md0") || (c[6] && c[6]!=' ')) return 0;
            md++;
        }
    }
    return md==1;
}

static int manet_apfs(void)
{
    if (!win_base || win_size<RESIDENT_RD_OFFSET+MANET_APFS_BYTES+RESIDENT_RD_RESERVE ||
        resident_rd_size!=MANET_APFS_BYTES) return 0;
    const uint8_t *b=(const uint8_t *)(uintptr_t)(win_base+RESIDENT_RD_OFFSET);
    return !memcmp(b+32,"NXSB",4) && identity_u32(b+36)==4096 &&
           identity_u32(b+40)==MANET_APFS_BYTES/4096 && identity_u32(b+44)==0;
}

static void manet_receive(int disk,uint64_t bytes)
{
    int before=manet.have_xnu+manet.ready;
    if (!disk) {
        manet.have_xnu=manet_payload(bytes);
        resident_rd_size=0; /* a new kernel cannot inherit a previous root */
    }
    manet.ready=manet.have_xnu && disk && bytes && manet_apfs();
    if (before!=manet.have_xnu+manet.ready) manet_update();
}

static void manet_enter_ios(int host)
{
    if (!manet.have_xnu || !manet.ready || download_to_ramdisk || !manet_apfs()) {
        if (host) fb_reply("FAIL","stage the XNU payload and complete iOS 27.2 APFS");
        if (manet.active) {
            manet.menu.result=START_WAIT;
            startup_update(&manet.menu,"USB","Waiting for iOS 27.2 over USB    -    Confirm when ready");
            manet_clean(800,2100);
        }
        return;
    }
    manet_exit("Starting iOS 27.2","Darwin XNU    -    APFS in RAM");
    manet.departed=1; /* no more GOP or key access, including from live USB */
    manet.ready=manet.have_xnu=0;
    host_last_cmd=manet_ticks();
    manet_renew_timer();
    wdt_pet();
    set_result("running",0,0);
    if (host) fb_reply("OKAY","");
    log_len=0;
    kernel_part_len=0;
    print("== XNULOADER run (usb) ==\nmanet-startup: XNU iOS 27.2 RAM\n");
    if (!run_kernel(0,0)) {
        set_result("not-started",0,0);
        compose_logs(NULL,0);
    }
}

static void manet_event(enum key event,int host)
{
    if (!manet.active) {
        if (host) fb_reply("FAIL","no active menu");
        return;
    }
    host_last_cmd=manet_ticks();
    enum target action=startup_step(&manet.menu,manet_ms(),event);
    if (action==START_IOS) {
        manet_enter_ios(host);
        return;
    }
    if (host) fb_reply("OKAY","");
    if (action==START_ANDROID) {
        manet_exit("Returning to Android","Restarting with the current boot slot");
        if (host) BS->stall(200000);
        ST->rt->reset_system(0,0,0,NULL);
    } else if (action==START_DIAG) {
        manet_exit("Fastboot Diagnostics","xnuloader    -    USB commands and logs");
    } else if (action==START_WAIT) {
        manet_clean(800,1630);
    } else {
        manet.active=0;
    }
}

/* Control and transfer share the existing xnuloader endpoint. No command
 * can interrupt a running kernel to open the menu or manipulate its RAM. */
static int manet_command(const char *cmd,int busy)
{
    if (str_eq(cmd,"getvar:startup")) {
        fb_reply("OKAY",manet.departed?"returned":!manet.active?"diagnostics":
            manet.menu.choice==0?"ios":manet.menu.choice==1?"android":"fastboot");
    } else if (str_eq(cmd,"getvar:startup-version")) {
#ifdef MANET_KEY_896
        fb_reply("OKAY","manet-ram2c");
#elif defined(MANET_KEY_TRACE)
        fb_reply("OKAY","manet-ram2b");
#elif defined(MANET_STARTUP_FV)
        fb_reply("OKAY","manet-ram2");
#else
        fb_reply("OKAY","manet-ram1");
#endif
    } else if (str_eq(cmd,"getvar:startup-ready")) {
        fb_reply("OKAY",manet.ready?"yes":"no");
    } else if (str_eq(cmd,"getvar:startup-keys")) {
        fb_reply("OKAY",manet.active && manet.keys_ok?"pmic":"usb");
    } else if (starts_with(cmd,"getvar:") || str_eq(cmd,"oem log") || str_eq(cmd,"oem stop") ||
               str_eq(cmd,"upload") || str_eq(cmd,"oem screenshot")) {
        return 0;
    } else if (busy) {
        fb_reply("FAIL","kernel running");
    } else if (str_eq(cmd,"reboot") || str_eq(cmd,"oem reboot")) {
        return 0;
    } else if (manet.departed) {
        fb_reply("FAIL","reboot before the next RAM session");
    } else if (str_eq(cmd,"oem startup menu")) {
        if (!manet.active) manet_open();
        fb_reply(manet.active?"OKAY":"FAIL",manet.active?"":"menu unavailable");
    } else if (str_eq(cmd,"oem startup up")) {
        manet_event(KEY_UP,1);
    } else if (str_eq(cmd,"oem startup down")) {
        manet_event(KEY_DOWN,1);
    } else if (str_eq(cmd,"oem startup power")) {
        manet_event(KEY_POWER,1);
    } else if (str_eq(cmd,"oem startup diag")) {
        manet_event(KEY_USB_TAKEOVER,1);
    } else if (str_eq(cmd,"oem run")) {
        manet_enter_ios(1);
    } else if (str_eq(cmd,"oem ramdisk none")) {
        manet_receive(1,0);
        return 0;
    } else if (str_eq(cmd,"oem ramdisk") || str_eq(cmd,"oem ramdisk append")) {
        if (!manet.have_xnu) fb_reply("FAIL","send iOS XNUP first");
        else return 0;
    } else if (starts_with(cmd,"download:")) {
        return 0;
    } else {
        fb_reply("FAIL","manet RAM profile");
    }
    return 1;
}

static void manet_poll(void)
{
    uint64_t now=manet_ms();
    if (now-manet.last_pet>=500) {
        wdt_pet();
        manet.last_pet=now;
    }
    if (!manet.active) return;
    enum key event=KEY_IDLE;
    if (manet.keys_ok && !manet_sample(&manet.keys,now,&event)) {
        manet.keys_ok=0;
        manet_update();
    }
#ifdef MANET_KEY_896
    if (manet.keys_ok && manet.keys.released && !manet.keys.last && !manet.keys.reported) {
        manet.keys.reported=1;
        print("manet-keys: all released, polling armed\n");
    }
#endif
    if (event!=KEY_IDLE) manet_event(event,0);
    BS->stall(500);
}
