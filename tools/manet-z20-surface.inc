// All entries are covered by gSurfaceLock. The client reference owns the
// task, map and surface lifetimes. Indexes survive fRefs array relocation.
struct SurfaceLink20 {
    task_t task;
    IOMemoryMap *map;
    MiniIOSurface *surface;
};
static SurfaceLink20 links20[96];

static bool eligible20(const MiniIOSurface *s)
{
    if (!s || s->client || s->clientReadOnly || !s->memory || !s->kbase ||
        s->kpixels!=s->kbase+PAGE_SIZE || PAGE_SIZE!=16384) return false;
    const auto &i=s->info;
    return !i.planeCount && !i.offset && i.width==828 && i.height==1792 &&
           i.bytesPerElement==4 && i.bytesPerRow==3328 && i.pixelFormat==0x42475241u &&
           i.allocSize==3328*1792 && s->memory->getLength()>=PAGE_SIZE+i.allocSize;
}
static void track20(task_t task, minisurf_client_ref *ref)
{
    if (!eligible20(ref->surface) || !ref->map || ref->pixelMap) return;
    for(unsigned n=0;n<96;++n)if(!links20[n].task){
        links20[n]={task,ref->map,ref->surface};
        ref->link20=n+1;
        return;
    }
}
static void untrack20(minisurf_client_ref *ref)
{
    if(!ref->link20)return;
    links20[ref->link20-1]={};
    ref->link20=0;
}
// No client pointers are dereferenced. Only an exact, live mapped pixel
// range may be retained. The shared state page is excluded from the range.
MiniIOSurface *manet_surface20(uint64_t,uint64_t);
MiniIOSurface *manet_surface20(uint64_t address,uint64_t length)
{
    if(!gSurfaceLock || !address || (address&16383) || length!=3328*1792)return nullptr;
    MiniIOSurface *found=nullptr;
    IOLockLock(gSurfaceLock);
    for(auto &link:links20){
        if(link.task!=current_task() || !link.map || !eligible20(link.surface))continue;
        if(link.map->getAddress()!=address-PAGE_SIZE ||
           link.map->getLength()<PAGE_SIZE+length)continue;
        if(found && found!=link.surface){found=nullptr;break;}
        found=link.surface;
    }
    if(found){
        surfaceHold(found);
        found->kernelHolds++;
        found->touched=mach_absolute_time();
    }
    IOLockUnlock(gSurfaceLock);
    return found;
}
