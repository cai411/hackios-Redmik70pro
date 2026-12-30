/* Dedicated CP timeline for private diagnostic surfaces. One producer.
 * Never treat a private sequence as a BoardGPU userspace fence. */
static MiniIOSurface *c12Pair[2];
static volatile uint32_t *c12Done;
static unsigned c12Expected[2];
static unsigned c12Next=7;
extern "C" bool manet_c12_track(MiniIOSurface *,MiniIOSurface *,volatile uint32_t *,unsigned);
extern "C" bool manet_c12_track(MiniIOSurface *a,MiniIOSurface *b,volatile uint32_t *done,unsigned seq)
{
    if(!a || !b || a==b || !done || seq!=c12Next || seq>37 || *done!=seq-1)return false;
    unsigned i=(seq>>1 ^ 1)&1;
    if(seq==7){
        c12Pair[0]=a;c12Pair[1]=b;c12Done=done;
    }
    if(a!=c12Pair[0] || b!=c12Pair[1] || done!=c12Done ||
       c12Pair[i]->shownReading || c12Pair[i]->drawn)return false;
    c12Expected[i]=seq;
    c12Next+=2;
    return true;
}
