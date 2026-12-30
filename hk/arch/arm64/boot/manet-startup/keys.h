/* manet only. Matches boot/dts/manet/{soc.dtsi,board.dts} and drivers/board/{spmi.h,buttons.c}.
 * Only the observer's EXT_READL transaction register is written. No PMIC configuration. */
#ifndef MANET_STARTUP_KEYS_H
#define MANET_STARTUP_KEYS_H
#include "startup.h"

#define MANET_ARB  0x0c400000u
#define MANET_OBS  0x0c440000u
#define MANET_PON  0x013u
#define MANET_VOL  0x18du
enum { M_UP=1, M_DOWN=2, M_POWER=4 };

#ifdef MANET_KEY_TRACE
#define KEY_FAIL(reason,a,b) do { \
    print("manet-keys: " reason " a=%x b=%x\n",(uint64_t)(a),(uint64_t)(b)); \
    return 0; \
} while(0)
#else
#define KEY_FAIL(reason,a,b) return 0
#endif

struct manet_keys {
    uintptr_t pon, vol;
    unsigned last, released;
#ifdef MANET_KEY_896
    unsigned reported;
#endif
    uint64_t changed, sampled;
};

/* Platform provides the clock and the memory accessors; the host test uses a model. */
static int manet_read8(uintptr_t channel, unsigned reg, unsigned *value)
{
    uint64_t began=manet_ticks();
    manet_observe(channel,(1u<<27)|(reg<<4));
    for (unsigned spins=0;spins<65536;spins++) {
        uint32_t status=manet_read32(channel+8);
        if (status&14u) KEY_FAIL("observer-status",channel+reg,status);
        if (status&1u) {
            *value=manet_read32(channel+0x18)&255u;
            return 1;
        }
        if (manet_ticks()-began>=manet_freq()/500) break;
    }
    KEY_FAIL("observer-timeout",channel,reg);
}

#ifdef MANET_KEY_896
/* Bus 0, EE0. See manet DTB and drivers/board/spmi.h for the v7 layout. */
#define MANET_CNFG 0x0c42d000u
_Static_assert(0x2000 + 896 * 4 <= 0x3000 && 896 * 32 <= 0x8000, "SPMI table bounds");
static int manet_key_channel(unsigned count, unsigned id, uintptr_t *where)
{
    unsigned matches=0, selected=0, local=0;
    for (unsigned i=0;i<count;i++) {
        if (((manet_read32(MANET_ARB+0x2000+4*i)>>8)&4095u)!=id) continue;
        if (!matches++) { selected=i; continue; }
        /* Only read ownership on duplicate PPIDs. Require a unique EE0 match. */
        if (matches==2) {
            if (!manet_mapped(MANET_CNFG,count*4,0)) KEY_FAIL("cnfg-map",id,i);
            local=(manet_read32(MANET_CNFG+4*selected)&7u)==0;
        }
        if (manet_read32(MANET_CNFG+4*i)&7u) continue;
        if (local) KEY_FAIL("ambiguous",id,i);
        local=1;
        selected=i;
    }
    if (!matches) KEY_FAIL("missing",id,count);
    if (matches>1 && !local) KEY_FAIL("no-local-channel",id,matches);
    *where=MANET_OBS+selected*32;
    return 1;
}
#endif

static int manet_find_keys(struct manet_keys *keys)
{
#ifndef MANET_KEY_TRACE
    if (!manet_mapped(MANET_ARB,0x3000,0) || !manet_mapped(MANET_OBS,0x4000,1))
        return 0;
    if ((manet_read32(MANET_ARB)>>28)!=7) return 0;
#else
    if (!manet_mapped(MANET_ARB,0x3000,0)) KEY_FAIL("arb-map",MANET_ARB,0);
    if (!manet_mapped(MANET_OBS,0x4000,1)) KEY_FAIL("observer-map",MANET_OBS,0);
    unsigned version=manet_read32(MANET_ARB);
    if ((version>>28)!=7) KEY_FAIL("version",version,0);
#endif
    unsigned count=manet_read32(MANET_ARB+4)&2047u;
#ifdef MANET_KEY_896
    if (!count || (count>512 && (version!=0x70010000 || count!=896)))
        KEY_FAIL("count",version,count);
    if (count>512 && !manet_mapped(MANET_OBS,32u*count,1))
        KEY_FAIL("observer-range",MANET_OBS,count);
    if (!manet_key_channel(count,MANET_PON,&keys->pon) ||
        !manet_key_channel(count,MANET_VOL,&keys->vol)) return 0;
    print("manet-keys: arb=%x count=%d pon=%x vol=%x\n",(uint64_t)version,(uint64_t)count,
          (uint64_t)keys->pon,(uint64_t)keys->vol);
#else
    if (!count || count>512) KEY_FAIL("count",version,count);
    for (unsigned i=0;i<count;i++) {
        unsigned id=(manet_read32(MANET_ARB+0x2000+4*i)>>8)&4095u;
        if (id!=MANET_PON && id!=MANET_VOL) continue;
        uintptr_t *where=id==MANET_PON ? &keys->pon : &keys->vol;
        if (*where) KEY_FAIL("ambiguous",id,i);
        *where=MANET_OBS+i*32;
    }
#endif
    unsigned t,s,mode,pull,en;
#ifndef MANET_KEY_TRACE
    return keys->pon && keys->vol &&
        manet_read8(keys->pon,4,&t) && t==1 && manet_read8(keys->pon,5,&s) && s==9 &&
        manet_read8(keys->vol,4,&t) && t==0x10 && manet_read8(keys->vol,5,&s) && s>=0x10 && s<=0x13 &&
        manet_read8(keys->vol,0x40,&mode) && !(mode&3) &&
        manet_read8(keys->vol,0x42,&pull) && (pull&7)<4 &&
        manet_read8(keys->vol,0x46,&en) && (en&0x80);
#else
    if (!keys->pon || !keys->vol) KEY_FAIL("missing",keys->pon,keys->vol);
    if (!manet_read8(keys->pon,4,&t)) return 0;
    if (t!=1) KEY_FAIL("pon-type",t,1);
    if (!manet_read8(keys->pon,5,&s)) return 0;
    if (s!=9) KEY_FAIL("pon-subtype",s,9);
    if (!manet_read8(keys->vol,4,&t)) return 0;
    if (t!=0x10) KEY_FAIL("vol-type",t,0x10);
    if (!manet_read8(keys->vol,5,&s)) return 0;
    if (s<0x10 || s>0x13) KEY_FAIL("vol-subtype",s,0x10);
    if (!manet_read8(keys->vol,0x40,&mode)) return 0;
    if (mode&3) KEY_FAIL("vol-mode",mode,0);
    if (!manet_read8(keys->vol,0x42,&pull)) return 0;
    if ((pull&7)>=4) KEY_FAIL("vol-pull",pull,4);
    if (!manet_read8(keys->vol,0x46,&en)) return 0;
    if (!(en&0x80)) KEY_FAIL("vol-enable",en,0x80);
    return 1;
#endif
}
#undef KEY_FAIL

/* All keys must be observed released for 32 ms before each press, including
 * after a USB transfer. Reject chords and emit exactly one edge per hold. */
static enum key manet_edge(struct manet_keys *keys,uint64_t now,unsigned mask)
{
    if (now-keys->sampled>80) {
        keys->released=0;
        keys->changed=now;
    }
    keys->sampled=now;
    if (mask!=keys->last) {
        keys->changed=now;
        keys->last=mask;
    }
    if (mask&(mask-1)) keys->released=0;
    if (now-keys->changed<32) return KEY_IDLE;
    if (!mask) keys->released=1;
    else if (keys->released) {
        keys->released=0;
        if (mask==M_UP) return KEY_UP;
        if (mask==M_DOWN) return KEY_DOWN;
        if (mask==M_POWER) return KEY_POWER;
    }
    return KEY_IDLE;
}

static int manet_sample(struct manet_keys *keys,uint64_t now,enum key *event)
{
    unsigned pon,vol;
    *event=KEY_IDLE;
    if (now-keys->sampled<8) return 1;
    if (!manet_read8(keys->pon,0x10,&pon) || !manet_read8(keys->vol,0x10,&vol)) return 0;
    *event=manet_edge(keys,now,((vol&1)?0:M_UP)|((pon&64)?M_DOWN:0)|((pon&128)?M_POWER:0));
    return 1;
}
#endif
