#include "startup.h"

struct Glyph { unsigned offset; unsigned char w,h; signed char x,y; unsigned char advance; };
#include "atlas.inc"
typedef struct startup_fb Surface;
typedef uint32_t Color;
enum { WHITE=0xfafafa, DIM=0xaeaeb8, CARD=0x1c1c20, EDGE=0x39393f, INK=0x111114 };

static Color native(const Surface *s, Color c) {
    if(s->order==GOP_RGBX) c=((c&255)<<16)|(c&0xff00)|((c>>16)&255);
    return c;
}
static Color mix(Color fg,Color bg,unsigned a) {
    unsigned rb=((fg&0xff00ff)*a+(bg&0xff00ff)*(256-a))>>8;
    unsigned g=((fg&0xff00)*a+(bg&0xff00)*(256-a))>>8;
    return (rb&0xff00ff)|(g&0xff00);
}
static void rect(const Surface *s,int x,int y,int w,int h,int r,Color c,Color bg) {
    Color solid=native(s,c);
    for(int j=0;j<h;j++) {
        volatile Color *row=s->pixels+(y+j)*(s->stride_bytes/4)+x;
        int dy=j<r?r-j-1:j>=h-r?j-h+r:0;
        for(int i=0;i<w;i++) {
            int dx=i<r?r-i-1:i>=w-r?i-w+r:0;
            if(dx&&dy) {
                int diff=r*r-dx*dx-dy*dy;
                if(diff<=0) continue;
                if(diff<2*r) {
                    row[i]=native(s,mix(c,bg,(unsigned)(128*diff/r)));
                    continue;
                }
            }
            row[i]=solid;
        }
    }
}
static void glyph(const Surface *s,int x,int y,const struct Glyph *g,Color c,Color bg) {
    x+=g->x; y+=g->y;
    if(x<0 || y<0 || x+g->w>(int)s->width || y+g->h>(int)s->height) return;
    unsigned k=0;
    for(int j=0;j<g->h;j++) {
        volatile Color *row=s->pixels+(y+j)*(s->stride_bytes/4)+x;
        for(int i=0;i<g->w;i++,k++) {
            unsigned v=alpha[g->offset+(k>>1)];
            unsigned a=(k&1)?v&15:v>>4;
            if(a) row[i]=native(s,mix(c,bg,(a*256+7)/15));
        }
    }
}
static const struct Glyph *letter(int f,unsigned char ch) {
    return glyphs+f*95+((ch>=32&&ch<127)?ch:'?')-32;
}
static int measure(int font,const char *p,int limit) {
    int n=0;
    while(*p && n<limit) n+=letter(font,*p++)->advance;
    return n;
}
static void text(const Surface *s,int x,int y,int font,const char *p,int limit,Color c,Color bg) {
    while (*p) {
        const struct Glyph *g=letter(font,*p++);
        if(g->advance>limit) break;
        glyph(s,x,y,g,c,bg);
        x+=g->advance; limit-=g->advance;
    }
}
static void center(const Surface *s,int y,int font,const char *p,Color c) {
    int w=measure(font,p,1312);
    text(s,(1440-w)/2,y,font,p,w,c,0);
}
static void card(const struct startup *m,unsigned i) {
    const Surface *s=&m->fb;
    int sel=i==m->choice, y=810+280*(int)i;
    int available=(m->enabled&(1u<<i))!=0;
    Color bg=sel?WHITE:CARD, fg=sel?INK:available?WHITE:0x82828a;
    Color sub=sel?0x54545b:DIM, tile=sel?0xe5e5ea:0x34343b;
    rect(s,52,y,1336,242,42,sel?WHITE:EDGE,0);
    rect(s,55,y+3,1330,236,39,bg,sel?WHITE:EDGE);
    rect(s,94,y+64,114,114,29,tile,bg);
    glyph(s,119,y+89,&glyphs[380+i],fg,tile);
    const char *name=i==0?"iOS 27.2":i==1?"Android":"Fastboot Diagnostics";
    const char *desc=i==0?"Darwin XNU Kernel  -  APFS System":i==1?"Qualcomm ABL  -  Android System":"USB Command & Log Channel";
    const char *tag=i==0?m->ios_badge:i==1?m->android_badge:"USB";
    if(!available) tag="OFF";
    if(!tag || !*tag || measure(3,tag,176)>176) tag="--";
    int w=measure(3,tag,176),x=1345-w-54;
    text(s,248,y+106,1,name,x-275,fg,bg);
    text(s,248,y+168,2,desc,x-275,sub,bg);
    rect(s,x,y+87,w+54,68,25,tile,bg);
    text(s,x+27,y+131,3,tag,w,fg,tile);
}
static void footer(struct startup *m,unsigned pct,unsigned left) {
    const Surface *s=&m->fb;
    rect(s,0,1730,1440,170,0,0,0);
    if(left) {
        char msg[]="Auto-boot in 00s    -    Vol: Select    Pwr: Confirm";
        msg[13]=left>=10?'1':' '; msg[14]=(char)('0'+left%10);
        rect(s,55,1750,1330,14,7,EDGE,0);
        int width=(int)(pct*1330/100);
        if(width) rect(s,55,1750,width<14?14:width,14,7,WHITE,EDGE);
        center(s,1850,2,msg,WHITE);
    } else center(s,1850,2,m->controls ? m->controls :
        "Volume Keys: Select Target    -    Power Key: Confirm",WHITE);
    m->last_percent=pct;
}
void startup_status(struct startup *m,const char *heading,const char *hint) {
    const Surface *s=&m->fb;
    rect(s,0,0,1440,3200,0,0,0);
    center(s,1450,1,heading,WHITE);
    center(s,1540,2,hint,DIM);
}
void startup_update(struct startup *m,const char *badge,const char *message) {
    m->ios_badge=badge;
    m->kernel=message;
    card(m,0);
    footer(m,0,0);
    rect(&m->fb,0,1990,1440,100,0,0,0);
    center(&m->fb,2032,2,message,DIM);
}
int startup_open(struct startup *m,uint64_t now,unsigned timeout) {
    if(!m) return -1;
    m->result=START_INVALID;
    Surface *s=&m->fb;
    if(!s->pixels || ((uintptr_t)s->pixels&3) || s->width!=1440 || s->height!=3200 ||
       (s->stride_bytes&3) || s->stride_bytes<5760 || s->stride_bytes>65536 ||
       s->bytes/(size_t)s->stride_bytes < s->height ||
       (s->order!=GOP_BGRX && s->order!=GOP_RGBX) ||
       !m->enabled || (m->enabled&~7u) || timeout>15) return -1;
    m->choice=(m->enabled&1)?0:(m->enabled&2)?1:2;
    m->seconds=m->choice==0?timeout:0;
    m->since_ms=now;
    rect(s,0,0,1440,3200,0,0,0);
    rect(s,658,298,124,124,62,EDGE,0);
    rect(s,661,301,118,118,59,CARD,EDGE);
    glyph(s,688,328,&glyphs[380],WHITE,CARD);
    center(s,504,0,"HackiOS Startup",WHITE);
    center(s,576,3,"REDMI K70 PRO   -   Select Boot System",DIM);
    for(unsigned i=0;i<3;i++) card(m,i);
    footer(m,100,m->seconds);
    center(s,1970,2,m->loader?m->loader:"Loader manet",DIM);
    center(s,2032,2,m->kernel?m->kernel:"Kernel unknown",DIM);
    m->result=START_WAIT;
    return 0;
}
enum target startup_step(struct startup *m,uint64_t now,enum key event) {
    if(!m || m->result!=START_WAIT) return START_INVALID;
    if(event==KEY_USB_TAKEOVER && (m->enabled&4)) return m->result=START_DIAG;
    if(event==KEY_POWER) return m->result=(enum target)(m->choice+1);
    if(event==KEY_UP || event==KEY_DOWN) {
        unsigned old=m->choice;
        do { m->choice=(m->choice+(event==KEY_UP?2:1))%3; } while(!(m->enabled&(1u<<m->choice)));
        card(m,old); card(m,m->choice);
        if(m->seconds) { m->seconds=0; footer(m,0,0); }
    }
    if(m->seconds && now>=m->since_ms) {
        uint64_t elapsed=now-m->since_ms;
        unsigned total=m->seconds*1000;
        if(elapsed>=total) return m->result=START_IOS;
        unsigned remaining=total-(unsigned)elapsed;
        unsigned pct=(remaining*100+total-1)/total;
        if(pct!=m->last_percent) footer(m,pct,(remaining+999)/1000);
    }
    return START_WAIT;
}
