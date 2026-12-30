/* Exercise the same policy, renderer, XNUP parser and acceptance checks as
 * loader.c. Firmware, SPMI transactions, USB transfers and XNU entry are mocks. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "../efi.h"
#include "identity.h"
static _Alignas(16) uint8_t payload[32<<20], sb[4096];
#define PAYLOAD_BASE ((uintptr_t)payload)
#include "../src/conventions.h"
#include "../src/xnu.h"
#include "../src/platform.h"
static int str_eq(const char *a,const char *b) { return strcmp(a,b)==0; }
static int starts_with(const char *a,const char *b) { return !strncmp(a,b,strlen(b)); }
static const char *key_problem;
static void print(const char *fmt,...) {
    if(starts_with(fmt,"manet-keys: "))key_problem=fmt+12;
}
#include "../src/payload.c"
#include "../src/identity_given.c"
static efi_system_table st,*ST=&st;
static efi_boot_services bs,*BS=&bs;
static efi_runtime_services rt;
static efi_gop gop,*GOP=&gop;
static efi_gop_mode mode;
static efi_gop_mode_info info;
static struct platform board;
static const struct platform *PLAT=&board;
static uint32_t frame[3200][1456];
static uint64_t host_last_cmd,log_len,kernel_part_len,win_base,win_size,resident_rd_size;
static int screen_quiet,USB=1,download_to_ramdisk;
static unsigned pets,starts,resets,timers,cleans,raw,timeout,map_ok=1,reads;
static uint64_t ticks;
static const char *answer,*detail;
static unsigned wide;
static uint64_t manet_ticks(void){return ticks++;}
static uint64_t manet_freq(void){return 1000000;}
static int manet_mapped(uint64_t p,uint64_t len,int write){
    if (wide==3 && p==0xc440000 && len>0x4000) return 0;
    (void)p;(void)len;(void)write;return map_ok;
}
static uint32_t reg_at,channel_at;
static unsigned key_fault;
static void manet_observe(uintptr_t channel,uint32_t req){
    assert(channel==0xc440000 || channel==0xc440020 || (wide && channel==0xc446fe0));
    assert((req&~0xff0u)==(1u<<27));
    channel_at=channel; reg_at=(req>>4)&255;reads++;
}
static uint32_t manet_read32(uintptr_t p){
    if (wide) {
        if (p==0xc400000)return wide==4 ? 0x70000000 : 0x70010000;
        if (p==0xc400004)return wide==2 ? 897 : 896;
        if (p==0xc402000)return 0x01300;
        if (p==0xc402dfc)return 0x18d00;
        if (p==0xc402004 && wide>=5)return 0x18d00;
        if (p>=0xc402000 && p<0xc402e00)return 0;
        if (p==0xc42d004)return wide==6?0:1;
        if (p==0xc42ddfc)return wide==7?1:0;
    }
    if (p==0xc42d000 || p==0xc42d004)return 0;
    if(p==0xc400000)return 0x70000000;
    if(p==0xc400004)return 2;
    if(p==0xc402000)return 0x01300;
    if(p==0xc402004)return key_fault==1?0x01300:key_fault==2?0:0x18d00;
    if(p==channel_at+8)return timeout?0:key_fault==3?4:1;
    assert(p==channel_at+0x18);
    int pon=channel_at==0xc440000;
    if(reg_at==4)return pon?1:16;
    if(reg_at==5)return pon?9:16;
    if(reg_at==0x42 && key_fault==4)return 5;
    if(reg_at==0x46)return key_fault==5?0:128;
    if(reg_at==0x10)return pon?(raw&4?128:0)|(raw&2?64:0):!(raw&1);
    return 0;
}
static void clean_dcache(uint64_t a,uint64_t b){
    assert(a>=mode.fb_base && b>a && b<=mode.fb_base+mode.fb_size);cleans++;
}
static void wdt_pet(void){pets++;}
static efi_status set_timer(uint64_t seconds,uint64_t code,uint64_t n,char16 *s){
    assert(seconds==600 && code>65535 && !n && !s);timers++;return 0;
}
static efi_status stall(uint64_t us){ticks+=us;return 0;}
static void reset(int kind,efi_status result,uint64_t n,void *data){
    assert(!kind && !result && !n && !data);resets++;
}
static void fb_reply(const char *kind,const char *text){answer=kind;detail=text;}
static void set_result(const char *s,uint64_t a,uint64_t b){(void)s;(void)a;(void)b;}
static void compose_logs(const char *log,uint64_t n){(void)log;(void)n;}
static int run_kernel(int a,uint64_t b);
#define MANET_STARTUP_TEST 1
#include "bridge.inc"
static int run_kernel(int a,uint64_t b){
    assert(!a && !b && !manet.active && manet.departed && timers && pets);
    starts++;return 1;
}
static void command(const char *cmd,int busy,int success){
    answer=NULL;
    assert(manet_command(cmd,busy));
    assert(answer && str_eq(answer,success?"OKAY":"FAIL"));
}
static void sample(unsigned mask){
    raw=mask;
    for(int i=0;i<7;i++){ticks+=10000;manet_poll();}
}
static void setup(void){
    memset(&manet,0,sizeof(manet));
    mode.info=&info;mode.info_size=sizeof(info);mode.fb_size=sizeof(frame);
    mode.fb_base=(uintptr_t)frame;
    info.width=1440;info.height=3200;info.pixels_per_scanline=1456;info.pixel_format=1;
    board.name="manet";board.fb_base=mode.fb_base;
    gop.mode=&mode; st.rt=&rt;rt.reset_system=reset;bs.stall=stall;bs.set_watchdog_timer=set_timer;
    win_base=(uintptr_t)sb-RESIDENT_RD_OFFSET;win_size=7ULL<<30;resident_rd_size=0;
    ticks=0;raw=0;timeout=0;reads=0;map_ok=1;
}
static void save_frame(const char *file){
    if(!file)return;
    FILE *f=fopen(file,"wb");assert(f);
    for(unsigned y=0;y<3200;y++)assert(fwrite(frame[y],4,1440,f)==1440);
    assert(fclose(f)==0);
}
static void save_choice(const char *file,const char *suffix){
    if(!file)return;
    char path[1024];
    int n=snprintf(path,sizeof(path),"%s.%s",file,suffix);
    assert(n>0 && (unsigned)n<sizeof(path));
    save_frame(path);
}
static void routes(const char *png){
    setup();manet_open();assert(manet.active && manet.keys_ok && !manet.menu.seconds && screen_quiet);
    save_frame(png);
    command("oem startup power",0,0);
    assert(manet.active && manet.menu.result==START_WAIT && !starts);
    assert(str_eq(detail,"stage the XNU payload and complete iOS 27.2 APFS"));
    sample(M_POWER);sample(M_POWER);assert(manet.menu.result==START_WAIT && !starts);
    sample(0);sample(M_POWER);assert(manet.active && !starts);
    sample(0);sample(M_UP|M_POWER);sample(M_POWER);assert(!starts);
    sample(0);sample(M_UP);sample(M_UP);assert(manet.menu.choice==2);
    save_choice(png,"fastboot");
    sample(0);sample(M_POWER);assert(!manet.active);
    command("getvar:startup",0,1);assert(str_eq(detail,"diagnostics"));
    command("oem startup menu",0,1);
    sample(0);sample(M_DOWN);sample(M_DOWN);assert(manet.menu.choice==1);
    save_choice(png,"android");
    sample(0);sample(M_POWER);assert(resets==1 && !manet.active);
    command("oem startup menu",0,1);
    timeout=1;sample(0);assert(!manet.keys_ok && manet.active);
    command("oem startup up",0,1);assert(manet.menu.choice==2);
    command("oem startup down",0,1);assert(!manet.menu.choice);
    command("oem startup power",0,0);assert(!starts && manet.active);
    command("oem startup diag",0,1);assert(!manet.active);
    command("oem startup menu",1,0);
    command("oem ramdisk append",0,0);
    command("oem run",0,0);
    const char *deny[]={"oem dsu patch 0","oem read boot_a 0 1000","oem hang","oem ramdisk patch 0",
        "set_active:b","flash:boot_b","erase:userdata","reboot-bootloader","oem run 999"};
    for(unsigned n=0;n<sizeof(deny)/sizeof(*deny);n++)command(deny[n],0,0);
    assert(!manet_command("oem log",1) && !manet_command("upload",0));
    for(unsigned y=0;y<3200;y++)for(unsigned x=1440;x<1456;x++)assert(!frame[y][x]);
    setup();map_ok=0;manet_open();assert(!manet.active && !reads);
    map_ok=1;mode.fb_size--;manet_open();assert(!manet.active && !reads);
    mode.fb_size++;info.pixel_format=3;manet_open();assert(!manet.active && !reads);
    info.pixel_format=0;board.name="unknown";manet_open();assert(!manet.active && !reads);
    board.name="manet";rt.reset_system=NULL;manet_open();assert(manet.active && manet.menu.enabled==5);
    command("oem startup down",0,1);assert(manet.menu.choice==2);
    puts("PASS GOP bounds, keys, watchdog, USB menu, diagnostics, Android cold-reset stub and command policy");
}
static void stage(const char *xnup,const char *apfs,int host){
    setup();manet_open();
    FILE *f=fopen(xnup,"rb");assert(f);
    size_t n=fread(payload,1,sizeof(payload),f);assert(n && feof(f));fclose(f);
    f=fopen(apfs,"rb");assert(f && fread(sb,1,sizeof(sb),f)==sizeof(sb));
    assert(!fseek(f,0,SEEK_END) && ftell(f)==(long)MANET_APFS_BYTES);fclose(f);
    manet_receive(0,n-1);assert(!manet.have_xnu);
    manet_receive(0,n);assert(manet.have_xnu && !manet.ready);
    struct payload_info pi;assert(parse_payload(&pi,0));
    char *line=(char *)pi.cmdline;
    char saved[12];memcpy(saved,line,sizeof(saved));memcpy(line,"ufs_write=1 ",12);
    assert(!manet_payload(n));memcpy(line,saved,12);
    resident_rd_size=MANET_APFS_BYTES-4096;manet_receive(1,4096);assert(!manet.ready);
    command("oem run",0,0);
    resident_rd_size=MANET_APFS_BYTES;sb[32]^=1;manet_receive(1,4096);assert(!manet.ready);
    sb[32]^=1;manet_receive(1,4096);assert(manet.ready);
    manet_receive(0,n);assert(!manet.ready && !resident_rd_size);
    resident_rd_size=MANET_APFS_BYTES;manet_receive(1,4096);assert(manet.ready);
    command("getvar:startup-ready",0,1);assert(str_eq(detail,"yes"));
    if(host)command("oem run",0,1);
    else {sample(0); sample(M_POWER);}
    assert(manet.departed && !manet.active);
    unsigned end=cleans;
    manet_open();manet_poll();command("oem startup menu",0,0);
    assert(end==cleans);
    printf("PASS real XNUP %zu and APFS header, %s handoff stub, no drawing after handoff\n",n,host?"USB":"power");
}
int main(int argc,char **argv){
    assert(argc==5 || argc==6);
#ifdef MANET_KEY_896
    for(wide=1;wide<=7;wide++){
        setup();key_problem=NULL;manet_open();
        if (wide==1 || wide==5) {
            assert(manet.keys_ok && manet.keys.vol==0xc446fe0 && reads==7);
            sample(0);assert(manet.keys.reported);
            sample(M_UP);assert(manet.menu.choice==2);
        } else {
            assert(!manet.keys_ok && !reads && key_problem);
        }
    }
    wide=0;
    puts("PASS v7 896-channel limits, owner selection, observer bounds and idle arming");
#endif
    for(key_fault=1;key_fault<=6;key_fault++){
        setup();key_problem=NULL;timeout=key_fault==6;
        manet_open();assert(manet.active && !manet.keys_ok);
        command("getvar:startup-keys",0,1);assert(str_eq(detail,"usb"));
        command("oem startup down",0,1);assert(manet.menu.choice==1);
#ifdef MANET_KEY_TRACE
        const char *expected[]={"","ambiguous ","missing ","observer-status ","vol-pull ",
                                "vol-enable ","observer-timeout "};
        assert(key_problem && starts_with(key_problem,expected[key_fault]));
#else
        assert(!key_problem);
#endif
    }
    key_fault=0;
    routes(argc==6?argv[5]:NULL);
    stage(argv[1],argv[2],0);stage(argv[3],argv[4],1);
    assert(starts==2 && resets==1);
    return 0;
}
