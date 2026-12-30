/* Real staged zb_blend calls. Only the second one can consume a three-plane
 * result. The first call uses a sampled ticket, the second an ordinary one. */
extern void verify_chain_panel(const uint32_t *,const uint32_t *,const uint32_t *,const uint32_t *);
static void *second_owner(void *arg){
    zb_buf *p=arg;
    assert(!zb_blend(p,p+1,p+2,16));
    return NULL;
}
static void chain_test(void){
    uint32_t row[256],out[256],ref[256],before[256],other[256];
    struct ca21_planes q=pair(4),t=pair(42);
    struct ca21_live invalid={.layers=q,.third=2,.tag=1};
    assert(ioctl(19,_IOWR('H',49,struct ca21_live),&invalid)<0 && errno==EBUSY);
    invalid.third=1;
    assert(ioctl(19,_IOWR('H',49,struct ca21_live),&invalid)<0 && errno==EBUSY);
    invalid.outer[0]=0x40102080;
    assert(ioctl(19,_IOWR('H',49,struct ca21_live),&invalid)<0 && errno==EBUSY);
    zb_buf a={q.top,1,256,1024},b={q.bottom,1,256,1024},o={row,1,256,1024};
    zb_attempts=39;
    assert(!zb_blend(&a,&b,&o,16));
    zf_over((void*)q.top,(void*)q.bottom,(void*)before,256);
    assert(ca21_count==1 && !ca21_served && !memcmp(row,before,1024));
    memcpy(other,row,1024);
    if(broken==12)row[54]^=1;
    if(broken==13)clock_count+=1001;
    if(broken==14)zf_window(2,1);
    if(broken==15)zb_attempts=552;
    if(broken==16)for(unsigned i=0;i<256;i++)t.top[i]=0xff102030u;
    a.data=t.top;b.data=broken==17?other:row;o.data=broken==11?row:out;
    zf_over((void*)t.top,b.data,(void*)ref,256);
    if(broken==18){
        zb_buf buffers[]={a,b,o};pthread_t th;
        assert(!pthread_create(&th,NULL,second_owner,buffers) && !pthread_join(th,NULL));
        assert(!ca21_tried && !ca21_bad && !ca21_served && !memcmp(ref,o.data,1024));
        puts("PASS cross-thread address reuse rejected");return;
    }
    if(broken==17){
        assert(!zb_blend(&a,&b,&o,16) && !ca21_tried && !memcmp(ref,out,1024));
        /* Equal bytes at another address must never be a chain. */
        b.data=row;o.data=row;
    }
    assert(!zb_blend(&a,&b,&o,16) && !memcmp(ref,o.data,1024));
    if(broken==17){
        assert(ca21_tried==1 && ca21_served==1 && ca21_used==1 && !ca21_bad);
        assert(ca21a_depth[0]==3 && ca21a_shared[0]==256 && ca21_events[0].seq==1);
        assert(ca21_events[0].fence==0x5101);
        verify_chain_panel(o.data,q.bottom,q.top,t.top);
        ca21_dump();
        puts("PASS three-plane direct, two ordered source-over commands, one fence, in-place CA result");
    }else if(broken<12){
        assert(ca21_tried==1 && !ca21_used && ca21_bad==1 && !ca21_served);
        puts("PASS bad outer, pixel or depth discarded");
    }else{
        assert(!ca21_tried && !ca21_bad && !ca21_served);
        puts("PASS no chain for modified, late, different phase, distant or opaque data");
    }
}
