/* Foreground reprojection for a single current, axis-aligned BGRA plane.
 * All four corners must agree. Never change the renderer's vertices,
 * sampling state or actual clip. Use the map only to prepare a candidate.
 * c54_match/c46_nearest compare the actual live operands before any write. */
struct c73_plan { double start[2],step[2]; };
struct c73_record { unsigned draw,mode,reason,raw[4][7],xf[4],ready; };
static struct c73_record c73_log[12];
static unsigned c73_seen,c73_valid,c73_identity,c73_resampled,c73_over,c73_copy;
static unsigned c73_bad[7],c73_step_miss,c73_value_miss,c73_mix_used;
static unsigned short c73_col[828],c73_row[1792];
static int c73_mapped;
static int c73_axis(double a,double b,double t0,double t1,unsigned size,struct c73_plan *p,unsigned k){
    // All destination pixel centres must be covered by the quad.
    if(!(a<=0.5 && b>size-0.5 && b>a))return 0;
    double step=(t1-t0)*size/(b-a),start=t0*size+(0.5-a)*step;
    double end=start+(size-1)*step;
    if(!(start>=0 && start<size && end>=0 && end<size))return 0;
    p->start[k]=start;p->step[k]=step;
    return 1;
}
static unsigned c73_quad(const struct c40_vertex *v,const uint8_t *sw,struct c73_plan *p,
                         struct c73_record *rec){
    float xf[4];
    memcpy(xf,sw+0x60,16);
    if(rec)memcpy(rec->xf,xf,16);
    double x[4],y[4],u[4],t[4];
    int invalid=0;
    for(unsigned j=0;j<4;j++){
        float a[7]={v[j].x,v[j].y,v[j].w,v[j].uv[0],v[j].uv[1],
                    __builtin_fmaf(v[j].uv[0],xf[0],xf[2]),
                    __builtin_fmaf(v[j].uv[1],xf[1],xf[3])};
        if(rec)memcpy(rec->raw[j],a,sizeof(a));
        x[j]=a[0];y[j]=a[1];u[j]=a[5];t[j]=a[6];
        if(!(v[j].w==1 && x[j]>=-8192 && x[j]<=8192 && y[j]>=-8192 && y[j]<=8192 &&
             u[j]>=-8 && u[j]<=8 && t[j]>=-8 && t[j]<=8))invalid=1;
    }
    if(invalid)return 1;
    unsigned corner[4],seen=0;
    // Allow either winding and a different first vertex.
    for(unsigned i=0;i<4;i++){
        unsigned k=(x[i]>=414) | ((y[i]>=896)<<1);
        if(seen&(1u<<k))return 2;
        seen|=1u<<k;corner[k]=i;
    }
    unsigned a=corner[0],b=corner[1],c=corner[2],d=corner[3];
    if(__builtin_fabs(x[a]-x[c])>0.001 || __builtin_fabs(x[b]-x[d])>0.001 ||
       __builtin_fabs(y[a]-y[b])>0.001 || __builtin_fabs(y[c]-y[d])>0.001)return 3;
    if(__builtin_fabs(u[a]-u[c])*828>0.001 || __builtin_fabs(u[b]-u[d])*828>0.001 ||
       __builtin_fabs(t[a]-t[b])*1792>0.001 || __builtin_fabs(t[c]-t[d])*1792>0.001)return 4;
    if(!c73_axis(x[a],x[b],u[a],u[b],828,p,0))return 5;
    if(!c73_axis(y[a],y[c],t[a],t[c],1792,p,1))return 6;
    return 0;
}
static int c73_project(const struct c40_vertex *v,const uint8_t *sw,struct c73_plan *p){
    unsigned n=ZB_ADD(c73_seen);
    struct c73_record *r=n<12?c73_log+n:NULL;
    unsigned reason=c73_quad(v,sw,p,r);
    if(r){r->draw=c40_token;r->mode=sw[16];r->reason=reason;ZB_SET(r->ready,1);}
    if(reason){ZB_ADD(c73_bad[reason]);return 0;}
    ZB_ADD(c73_valid);return 1;
}
/* Called only with c23_gate held. Recheck every index before casting. */
static int c73_map(const struct c73_plan *p){
    unsigned changed=0;
    for(unsigned k=0;k<2;k++){
        unsigned n=k?1792:828;
        unsigned short *line=k?c73_row:c73_col;
        for(unsigned i=0;i<n;i++){
            double v=p->start[k]+i*p->step[k];
            if(!(v>=0 && v<n))return 0;
            line[i]=(unsigned short)v;
            changed|=line[i]!=i;
        }
    }
    c73_mapped=changed;
    if(changed)ZB_ADD(c73_resampled);else ZB_ADD(c73_identity);
    return 1;
}
static void c73_fill(uint32_t *d,uintptr_t src,uintptr_t pitch,unsigned y){
    const uint32_t *s=(const uint32_t *)(src+pitch*c73_row[y]);
    if(!c73_mapped)memcpy(d,s,828*4);
    else for(unsigned x=0;x<828;x++)d[x]=s[c73_col[x]];
}
static void c73_dump(void){
    say("manet-z73: seen=%u valid=%u identity=%u mapped=%u over=%u copy=%u mixed_used=%u step_miss=%u value_miss=%u\n",
        c73_seen,c73_valid,c73_identity,c73_resampled,c73_over,c73_copy,c73_mix_used,c73_step_miss,c73_value_miss);
    for(unsigned i=0;i<12;i++){
        const struct c73_record *r=c73_log+i;
        if(!ZB_GET(r->ready))continue;
        say("manet-z73: quad=%u draw=%u mode=%u reason=%u xf=%x,%x,%x,%x\n",
            i,r->draw,r->mode,r->reason,r->xf[0],r->xf[1],r->xf[2],r->xf[3]);
        for(unsigned j=0;j<4;j++){
            const unsigned *a=r->raw[j];
            say("manet-z73: q=%u v=%u xyw=%x,%x,%x raw=%x,%x uv=%x,%x\n",
                i,j,a[0],a[1],a[2],a[3],a[4],a[5],a[6]);
        }
    }
}
