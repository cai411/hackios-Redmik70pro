// Metadata only. Same lifetime and serialization as links20. Never retain pixels.
struct Link31 { task_t task; IOMemoryMap *map; MiniIOSurface *s; unsigned serial,writers; };
static Link31 links31[4096];
static unsigned serial31;
static void track31(task_t task,minisurf_client_ref *ref){
    auto *s=ref->surface;
    if(!s || !ref->map || ref->pixelMap || s->client)return;
    const auto &i=s->info;
    if(i.planeCount || i.offset || !i.width || !i.height || (i.bytesPerElement!=1 && i.bytesPerElement!=8 &&
       (i.bytesPerElement!=4 || i.pixelFormat!=0x42475241u)) || (uint64_t)i.width*i.bytesPerElement>i.bytesPerRow ||
       (uint64_t)i.bytesPerRow*i.height>i.allocSize ||
       ref->map->getLength()<(uint64_t)PAGE_SIZE+i.allocSize)return;
    unsigned start=i.bytesPerElement==4?0:2048;
    for(unsigned j=start;j<start+2048;j++)if(!links31[j].task){
        links31[j]={task,ref->map,s,++serial31,0};
        ref->link31=j+1;return;
    }
}
static void write31(minisurf_client_ref *ref,bool locking){
    if(!ref->link31)return;
    auto &l=links31[ref->link31-1];
    if(locking)l.writers++;
    else if(l.writers)l.writers--;
    l.serial=++serial31;
}
extern "C" void manet_ca31_lookup(struct ca31_req *);
extern "C" void manet_ca31_lookup(struct ca31_req *r){
    bzero(r->view,sizeof(r->view));
    if(!gSurfaceLock || !r->n || r->n>828)return;
    IOLockLock(gSurfaceLock);
    task_t task=current_task();
    unsigned start=r->pad==8 || r->pad==1 ? 2048:0;
    for(unsigned j=start;j<start+2048;j++){
        auto &l=links31[j];
        if(l.task!=task || !l.s)continue;
        const auto &i=l.s->info;
        unsigned bytes=i.bytesPerElement;
        if(bytes!=(start?r->pad:4))continue;
        uint64_t base=l.map->getAddress()+PAGE_SIZE;
        for(unsigned k=0;k<(start?1u:3u);k++){
            uint64_t off=r->ptr[k]-base;
            if(off>=i.allocSize || (off%bytes))continue;
            unsigned y=off/i.bytesPerRow,x=off%i.bytesPerRow;
            if(y>=i.height || (x%bytes) || x/bytes+(k? r->n:1)>i.width)continue;
            auto &v=r->view[k];
            if(v.sid){v={};v.sid=~0u;continue;}
            v.sid=l.s->sid;v.serial=l.serial;v.writers=l.writers;
            v.w=i.width;v.h=i.height;v.pitch=i.bytesPerRow;v.x=x/bytes;v.y=y;
        }
    }
    IOLockUnlock(gSurfaceLock);
}
