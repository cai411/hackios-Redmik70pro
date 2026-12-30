/* Appended to the driver test's host models by the A/B sweep script.
 * Deterministic linear and clamped rows. These data are synthetic. */
static unsigned seed=826;
static unsigned advance_rng(void){seed=seed*1664525u+1013904223u;return seed;}

static void check_centers(const struct z2_row *r,const struct z3_plan *p)
{
    unsigned cursor=0,edge=0;
    assert(p->count && p->count<=8 && p->error<=1000 && p->edges<=2);
    for(unsigned j=0;j<p->count;j++){
        const struct z3_rect *v=p->rect+j;
        assert(v->first==cursor && v->last>=cursor && v->last<Z2_N && v->right>=v->left);
        unsigned count=v->last+1-v->first;
        int duplicate=v->left>=Z2_W*256;
        if(duplicate){
            assert(edge<p->edges && v->left==(Z2_W+4*edge+1)*256 && v->right==v->left+256);
            assert(p->column[edge]<Z2_W);
        }else assert(v->right<=(Z2_W-1)*256);
        for(unsigned i=0;i<count;i++){
            uint32_t uv=r->uv[cursor++];
            assert((uv>>16)==v->y);
            double x=duplicate ? p->column[edge]*256.0 :
                v->left-128.0+(i+.5)*(v->right-v->left+256.0)/count;
            double error=x-(uv&65535);
            assert(error>=-1.000001 && error<=1.000001);
        }
        edge+=duplicate;
    }
    assert(cursor==Z2_N && edge==p->edges);
}

int main(void)
{
    struct z2_row *r=&manet_z2_row;
    unsigned hist[9]={0},count=0,covered=0;
    for(unsigned trial=0;trial<8192;trial++){
        int step=4200+advance_rng()%61500;
        int length=step*255;
        int x0=(int)(advance_rng()%(230*65536+length/2))-length*3/4;
        for(int i=0;i<256;i++){
            int x=(x0+step*i)/256;
            x=x<0?0:x>229*256?229*256:x;
            r->uv[i]=(19449u<<16)|(unsigned)x;
        }
        if(r->uv[255]-r->uv[0]<16*256)continue;
        struct z3_plan p;
        count++;
        if(!z3_make(r,&p)){
            hist[0]++;
            printf("fallback id=%u start=%d step=%d\n",trial,x0,step);
            continue;
        }
        hist[p.count]++;
        covered+=p.count;
        check_centers(r,&p);
    }
    printf("eligible=%u rectangles=%u",count,covered);
    for(unsigned j=0;j<=8;j++)printf(" %u:%u",j,hist[j]);
    puts("");
    assert(count==8102);
#ifdef TEST_NEW
    assert(hist[0]==0);
#else
    assert(hist[0]==7);
#endif
    /* Actual packet builder, guarded outputs and four-batch point baseline.
     * Explicitly include the seven formerly unrepresentable right edges. */
    const int edges[][2]={{312796,57831},{865429,55643},{3256958,46173},
        {7885499,28033},{5628574,36853},{5144773,38789},{-918365,62477}};
    for(unsigned i=0;i<sizeof(r->mask);i++)r->mask[i]=advance_rng()>>24;
    for(unsigned t=0;t<7;t++){
        for(int i=0;i<256;i++){
            int x=(edges[t][0]+i*edges[t][1])/256;
            x=x<0?0:x>229*256?229*256:x;
            r->uv[i]=(19449u<<16)|(unsigned)x;
            r->native[i]=z2_model(r->mask,r->uv[i]);
        }
        unsigned head=7960;
        struct b5f_state a={head,0,0,0,0};
        manet_z2_state=1;
        assert(z2_run(&a,ring,&head,src,dst) && a.points==256 && manet_z2_state==3);
#ifdef TEST_NEW
        assert(a.merged==7);
#else
        assert(a.merged==0);
#endif
    }
    return 0;
}
