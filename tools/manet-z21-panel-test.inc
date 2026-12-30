/* Software model for the fixed A2D packet family. Hardware timing and
 * frame rate cannot be inferred. Confirm using a separate interpretation
 * of the original userspace layers (including row strides and overlap). */
static uint32_t surfaces[3][74][263];
static unsigned painted;
static void simulate_draw(uint32_t *p,unsigned i){
    assert(i<d30.count && p[32]==1 && p[46]==1 && p[34]==90 && p[47]==832*32);
    assert(p[44]==(d30.rect[i].w | d30.rect[i].h<<15));
    unsigned x0=p[54]&65535,y0=p[54]>>16,x1=(p[56]&65535)+1,y1=(p[56]>>16)+1;
    unsigned u0=p[49]>>8,v0=p[51]>>8,sw=(p[50]>>8)+1-u0,sh=(p[52]>>8)+1-v0;
    assert(x0<x1 && y0<y1 && x1<=1440 && y1<=3200 && sw && sh);
    assert(u0+sw<=d30.rect[i].w && v0+sh<=d30.rect[i].h);
    for(unsigned y=y0;y<y1;y++)for(unsigned x=x0;x<x1;x++){
        unsigned u=(u0<<16)+u_axis(x-x0,sw,x1-x0);
        unsigned v=(v0<<16)+u_axis(y-y0,sh,y1-y0);
        uint32_t color=d30_sample(d30_src(i),u,v,d30.rect[i].w,d30.rect[i].h);
        uint32_t *pixel=d30_dst()+y*D30_X+x;
        *pixel=p[14]?u_over(color,*pixel):color;
    }
    painted++;
}
static void manet_z16_publish(unsigned seq){
    assert(seq==++v_request);
    assert(d30_job(&gpu,ring,&head,src,dst,seq));
}
static unsigned center(unsigned x,unsigned from,unsigned to){
    int64_t twice=(int64_t)(x*2+1)*from-to;
    int64_t q=twice*32768/to,limit=(from-1)*65536;
    return q<=0?0:q>limit?(unsigned)limit:(unsigned)q;
}
static unsigned axis[4][D30_X];
static uint32_t reference_texel(struct d30_input *l,unsigned u,unsigned v){
    const uint32_t *row=(const uint32_t *)(l->pixels+(v/65536)*l->stride);
    const uint32_t *p=row+u/65536;
    uint64_t fx=u%65536,fy=v%65536;
    unsigned dx=fx!=0,dy=fy?l->stride/4:0;
    uint64_t a=(65536-fx)*(65536-fy),b=fx*(65536-fy),c=(65536-fx)*fy,d=fx*fy;
    uint32_t result=0;
    for(unsigned k=0;k<32;k+=8){
        uint64_t sum=a*((p[0]>>k)&255)+b*((p[dx]>>k)&255)+c*((p[dy]>>k)&255)+d*((p[dx+dy]>>k)&255);
        result|=(uint32_t)((sum+2147483648ULL)/4294967296ULL)<<k;
    }
    return result;
}
static unsigned verified;
static void check_panel(unsigned count){
    unsigned before=painted;
    for(unsigned i=0;i<count;i++){
        struct d30_rect r=layers[i].rect;
        for(unsigned x=r.x;x<r.right;x++)axis[i][x]=center(x-r.x,r.w,r.right-r.x);
    }
    for(unsigned y=0;y<D30_Y;y++){
        unsigned v[4]={0};
        for(unsigned j=0;j<count;j++){
            struct d30_rect r=layers[j].rect;
            if(y>=r.y && y<r.bottom)v[j]=center(y-r.y,r.h,r.bottom-r.y);
        }
        for(unsigned x=0;x<D30_X;x++){
            uint32_t px=reference_texel(&layers[0],axis[0][x],v[0]);
            for(unsigned j=1;j<count;j++){
                struct d30_rect r=layers[j].rect;
                if(x>=r.x && x<r.right && y>=r.y && y<r.bottom)
                    px=expected(reference_texel(&layers[j],axis[j][x],v[j]),px);
            }
            if(panel[y][x]!=px){
                fprintf(stderr,"frame %u x %u y %u got %#x expected %#x\n",verified,x,y,panel[y][x],px);
                abort();
            }
        }
    }
    assert(before==painted);
    verified++;
}
void setup_panel(void){
    for(unsigned y=0;y<1792;y++)
        for(unsigned x=0;x<828;x++)input[y][x]=0xff000000u|((257*x+439*y)&0xffffffu);
    for(unsigned i=0;i<3;i++){
        layers[i+1]=(struct d30_input){{256,72,80+64*i,250+12*i,816-i*44,450+i*24},
            (const uint8_t *)surfaces[i],sizeof(surfaces[i][0]),11+i};
        for(unsigned y=0;y<74;y++)for(unsigned x=0;x<263;x++){
            unsigned a=i==0?112:i==1?80:144;
            surfaces[i][y][x]=a<<24|((x+i*7)%a)<<16|((y+i)%a)<<8|((y+x*11+i)%a);
        }
    }
}
void feed_row(unsigned row,const void *p){
    assert(row<6);
    memcpy(&input[180+row][191],p,1024);
    memcpy(surfaces[0][32+row],p,1024);
}
void verify_chain_panel(const uint32_t *row,const uint32_t *base,const uint32_t *middle,const uint32_t *outer){
    /* Compute the independently rounded value of the three original inputs.
     * Only the actual CA destination enters the new primary texture. */
    assert(run(305,1)==1 && reply.checks==143 && !reply.maxerr);
    uint32_t old[450];
    for(unsigned x=0;x<450;x++)old[x]=panel[322][330+x];
    for(unsigned i=0;i<256;i++){
        assert(row[i]==expected(outer[i],expected(middle[i],base[i])));
        input[180][191+i]=row[i];
    }
    assert(run(306,1)==1 && reply.commands==1 && reply.pixels<10000 && !reply.maxerr);
    unsigned changed=0;
    for(unsigned x=0;x<450;x++)changed+=old[x]!=panel[322][330+x];
    assert(changed>400);
    check_panel(1);
    assert(run(307,1)==2 && !reply.commands);
    printf("PASS simulated CA three-plane result reached panel, %u changed samples on row 322, 4608000 checked pixels, duplicate suppressed\n",changed);
}
void finish_panel(void){
    assert(painted==4);
    assert(run(303,4)==1 && reply.commands==4 && reply.checks==143 && !reply.maxerr);
    check_panel(4);
    uint32_t old=panel[362][400];
    struct d30_input t=layers[2];layers[2]=layers[3];layers[3]=t;
    assert(run(304,4)==1 && reply.commands==4 && panel[362][400]!=old);check_panel(4);
    assert(run(305,1)==1 && reply.commands==1);check_panel(1);
    unsigned head0=head;
    assert(run(306,1)==2 && !reply.pixels && !reply.commands && head==head0);
    input[1791][827]^=0x00010203;
    assert(run(307,1)==1 && reply.pixels<10000 && reply.commands==1);check_panel(1);
    assert(verified==5 && painted==14);
    printf("PASS simulated 5 frames, %u panel pixels, %u display commands, 1 suppressed duplicate\n",
        verified*1440*3200,painted);
}
