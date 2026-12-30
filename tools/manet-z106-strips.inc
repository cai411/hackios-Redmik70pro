/* Map three 256-wide source bands side by side on the existing CA22
 * surface. Each band owns its bottom neighbour. Never filter across seams. */
static uint64_t c106_wait;
static unsigned c106_chance,c106_repeat,c106_defer,c106_age,c106_selected;
static unsigned c106_verified[3],c106_used[3],c106_stale[3],c106_miss;
static int c106_candidate(const struct z22_view *v,unsigned k,unsigned n,unsigned flags){
    const struct z22_key *a=&v->key;
    if(flags || (k!=1 && k!=2) || n!=256 || a->dx!=65536 || a->x<32768 ||
       (a->x&65535)!=32768 || a->h<193 || !(v->qy&255) || v->y<32768)return 0;
    unsigned x=(unsigned)a->x>>16,y=v->qy>>8;
    return x+256+(k==1)<=a->w && y+1<a->h;
}
static int c106_plan(struct za_strip *p,const struct z22_view *v){
    unsigned rows=(v->key.h-1)/3;
    if(rows>ZA_ROWS)rows=ZA_ROWS;
    if(rows<64)return 1;
    unsigned y=v->qy>>8,frac=v->qy&255;
    unsigned top=y>rows/2?y-rows/2:0;
    if(top+3*rows>=v->key.h)top=v->key.h-3*rows-1;
    if(y<top || y>=top+3*rows || !frac)return 1;
    p->n=p->width=256;p->key=v->key;p->top=(int)top;
    p->first=(unsigned)v->key.x>>16;
    struct ca22_req *r=&p->io;
    r->width=CA22_WIDTH;r->pitch=CA22_PITCH;r->rows=rows;r->height=rows+1;
    r->x0=0;r->x1=(CA22_WIDTH-1)*256;r->y0=frac;r->y1=(rows-1)*256+frac;
    return !ca22_valid(r);
}
static void c106_snapshot(struct c78_lane *l,const struct za_strip *p,const struct z22_view *v){
    const uint8_t *first=v->src+p->top*v->stride+4*p->first;
    for(unsigned j=0;j<p->io.height;j++){
        uint32_t *d=l->image+j*CA22_PITCH;
        for(unsigned b=0;b<3;b++)memcpy(d+b*256,first+(j+b*p->io.rows)*v->stride,1024);
        memset(d+768,0,4*(CA22_PITCH-768));
    }
}
static int c106_line(const struct za_strip *p,const struct z22_view *v,unsigned flags){
    int row=(int)(v->qy>>8)-p->top;
    if(flags || (v->qy&255)!=p->io.y0 || row<0 || (unsigned)row>=3*p->io.rows)return -1;
    return row;
}
static unsigned c106_offset(const struct za_strip *p,unsigned row){
    return (row%p->io.rows)*CA22_PITCH+256*(row/p->io.rows);
}
static int c106_same(const struct c78_lane *l,const struct z22_view *v,unsigned row){
    const struct za_strip *p=&l->strip;
    const uint8_t *src=v->src+((unsigned)p->top+row)*v->stride+4*p->first;
    const uint32_t *snap=l->image+c106_offset(p,row);
    return !memcmp(src,snap,1024) && !memcmp(src+v->stride,snap+CA22_PITCH,1024);
}
static void c106_dump(void){
    say("manet-z106: eligible=%u repeated=%u deferred=%u selected=%u age=%u miss=%u\n",
        c106_chance,c106_repeat,c106_defer,c106_selected,c106_age,c106_miss);
    for(unsigned b=0;b<3;b++)
        say("manet-z106t: band=%u checked=%u used=%u stale=%u\n",
            b,c106_verified[b],c106_used[b],c106_stale[b]);
}
