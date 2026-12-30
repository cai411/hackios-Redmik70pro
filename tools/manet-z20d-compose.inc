/* Full-frame A2D compositor. The presenter owns staging except between
 * publication and retirement. Device reads no live IOSurface or panel VA. */
struct d30_span { uint16_t left,right; };
struct d30_work {
    unsigned seq,count,owner,previous,last_count,pixels;
    unsigned left,top,right,bottom;
    struct d30_span damage[D30_H];
    struct d30_rect rect[D30_MAX];
    unsigned gpu_us,commands;
};
static struct d30_work d30;
static bool d30_valid(const struct d30_rect *r,unsigned index){
    if(!r->w || !r->h || r->w>D30_W || r->h>D30_H ||
       r->x>=r->right || r->right>D30_X || r->y>=r->bottom || r->bottom>D30_Y)return false;
    return index || (r->w==D30_W && r->h==D30_H && !r->x && !r->y &&
                     r->right==D30_X && r->bottom==D30_Y);
}
static struct d30_span d30_bounds(unsigned y){
    int v=((2*(int)y+1)*D30_H-D30_Y)*128/D30_Y;
    unsigned a=v>0?(unsigned)v>>8:0;
    struct d30_span s=d30.damage[a];
    if(a+1<D30_H && (v&255) && v>0){
        struct d30_span t=d30.damage[a+1];
        if(t.left<s.left)s.left=t.left;
        if(t.right>s.right)s.right=t.right;
    }
    return s;
}
static void d30_stage(const struct d30_input *layers,unsigned count,unsigned frame){
    const bool reuse=d30.previous && frame==d30.previous+1 && count==1 && d30.last_count==1;
    d30.previous=0;
    d30.count=count;
    d30.left=D30_X;d30.right=0;d30.top=D30_Y;d30.bottom=0;d30.pixels=0;
    for(unsigned i=0;i<count;i++){
        struct d30_rect r=layers[i].rect;
        d30.rect[i]=r;
        for(unsigned y=0;y<r.h;y++){
            const uint8_t *row=layers[i].pixels+(size_t)y*layers[i].stride;
            uint8_t *dst=(uint8_t *)(d30_src(i)+y*D30_P);
            unsigned l=0,h=18;
            if(reuse){
                while(l+3<=h && d30_equal(row+l*184,dst+l*184,552))l+=3;
                if(l==h){d30.damage[y]=(struct d30_span){D30_X,0};continue;}
                while(l<h && d30_equal(row+l*184,dst+l*184,184))l++;
                while(h>l && d30_equal(row+(h-1)*184,dst+(h-1)*184,184))h--;
            }
            unsigned begin=l*184,end=reuse?h*184:r.w*4;
            memcpy(dst+begin,row+begin,end-begin);
            // Clean only new texture data. Other rows were left GPU-readable.
            d30_clean(dst,begin,end);
            if(!i){
                d30.damage[y]=(struct d30_span){(uint16_t)((l?l-1:0)*80),
                                                  (uint16_t)((h<18?h+1:18)*80)};
            }
        }
    }
    b53_fence(NULL);
    for(unsigned y=0;y<D30_Y;y++){
        struct d30_span s=d30_bounds(y);
        if(s.left>=s.right)continue;
        d30.pixels+=s.right-s.left;
        if(s.left<d30.left)d30.left=s.left;
        if(s.right>d30.right)d30.right=s.right;
        if(y<d30.top)d30.top=y;
        d30.bottom=y+1;
    }
    // Integral scale periods preserve bilinear pixel centres. Include a
    // filter halo outside the part actually copied into the scanout.
    if(d30.pixels){
        if(d30.left)d30.left-=80;
        if(d30.right<D30_X)d30.right+=80;
        d30.top=d30.top>25?(d30.top/25-1)*25:0;
        d30.bottom=d30.bottom<D30_Y-25?((d30.bottom+24)/25+1)*25:D30_Y;
    }
}
static unsigned d30_emit(uint32_t *p,unsigned capacity){
    if(!d30.count || d30.count>D30_MAX || capacity<d30.count*72 || !d30.pixels ||
       d30.left>=d30.right || d30.right>D30_X || d30.top>=d30.bottom || d30.bottom>D30_Y ||
       d30.left%80 || d30.right%80 || d30.top%25 || d30.bottom%25)return 0;
    for(unsigned i=0;i<d30.count;i++,p+=72){
        struct d30_rect r=d30.rect[i];
        if(!d30_valid(&r,i))return 0;
        unsigned sx=0,sy=0,ex=r.w,ey=r.h;
        if(!i){
            r.x=d30.left;r.y=d30.top;r.right=d30.right;r.bottom=d30.bottom;
            sx=r.x/80*46;sy=r.y/25*14;ex=r.right/80*46;ey=r.bottom/25*14;
        }
        c29_cmd(p);
        if(p[13]!=c28_reg(0x8c01,1) || p[14] || p[31]!=0x610d4000u ||
           p[32] || p[34]!=90 || p[54] || p[56]!=((99u<<16)|1439u))return 0;
        p[14]=i?U_BLEND:0;
        p[31]=(uint32_t)D30_IOVA(D30_MAX);p[32]=D30_IOVA(D30_MAX)>>32;
        p[44]=r.w|(r.h<<15);
        p[45]=(uint32_t)D30_IOVA(i);p[46]=D30_IOVA(i)>>32;
        p[47]=(D30_P*4)<<3;
        p[49]=sx<<8;p[50]=(ex-1)<<8;p[51]=sy<<8;p[52]=(ey-1)<<8;
        p[54]=(r.y<<16)|r.x;p[56]=((r.bottom-1)<<16)|(r.right-1);
        p[70]=p[13];p[71]=0;
    }
    return 72*d30.count;
}
static uint32_t d30_ref(unsigned x,unsigned y){
    uint32_t result=0;
    for(unsigned i=0;i<d30.count;i++){
        struct d30_rect r=d30.rect[i];
        if(x<r.x || x>=r.right || y<r.y || y>=r.bottom)continue;
        unsigned u=u_axis(x-r.x,r.w,r.right-r.x);
        unsigned v=u_axis(y-r.y,r.h,r.bottom-r.y);
        uint32_t layer=d30_sample(d30_src(i),u,v,r.w,r.h);
        result=i?u_over(layer,result):layer;
    }
    return result;
}
static bool d30_verify(struct d30_reply *report){
    // Compare the GPU target against the captured layers before making
    // stores to the panel. Include the first/last changed row and corners.
    unsigned left=d30.left,top=d30.top,w=d30.right-left,h=d30.bottom-top;
    for(unsigned j=0;j<11;j++){
        unsigned y=top+1+(h-3)*j/10;
        if(!top && !j)y=0;
        if(top+h==D30_Y && j==10)y=D30_Y-1;
        for(unsigned k=0;k<13;k++){
            unsigned x=left+1+(w-3)*k/12;
            if(!left && !k)x=0;
            if(left+w==D30_X && k==12)x=D30_X-1;
            uint32_t gpu=d30_dst()[y*D30_X+x],cpu=d30_ref(x,y);
            report->checks++;
            for(unsigned shift=0;shift<32;shift+=8){
                unsigned a=(gpu>>shift)&255,b=(cpu>>shift)&255,d=a>b?a-b:b-a;
                if(d>report->maxerr)report->maxerr=d;
            }
        }
    }
    return report->maxerr<=1+d30.count;
}
static void d30_display(volatile uint64_t *panel,struct d30_reply *report){
    const uint64_t *out=(const uint64_t *)d30_dst();
    unsigned stride=D30_X/2;
    for(unsigned y=d30.top;y<d30.bottom;y++){
        struct d30_span s=d30_bounds(y);
        if(s.left>=s.right)continue;
        unsigned start=y*stride+s.left/2,end=y*stride+s.right/2;
        for(unsigned p=start;p<end;p+=4){
            uint64_t a=out[p],b=out[p+1],c=out[p+2],d=out[p+3];
            panel[p]=a;panel[p+1]=b;panel[p+2]=c;panel[p+3]=d;
        }
    }
    b53_fence(NULL);
    // 8 x 6 stable screen grid plus selected stores in actual damage.
    uint32_t hash=2166136261u;
    unsigned next=0;
    for(unsigned j=0;j<6;j++)for(unsigned k=0;k<8;k++){
        unsigned at=((2*j+1)*D30_Y/12)*stride+(2*k+1)*stride/16;
        uint64_t v=panel[at];
        hash=(hash^(uint32_t)v)*16777619u;
        hash=(hash^(uint32_t)(v>>32))*16777619u;
    }
    for(unsigned y=d30.top;y<d30.bottom && report->samples<16;y++){
        struct d30_span s=d30_bounds(y);
        if(y<next || s.left>=s.right)continue;
        unsigned at=y*stride+(s.left+s.right)/4;
        report->mismatch+=panel[at]!=out[at];
        report->samples++;
        next=y+(d30.bottom-d30.top)/16;
    }
    report->hash=hash;
}
