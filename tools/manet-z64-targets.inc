/* Track metadata only. The CA31 ioctl already filters BGRA. Its target
 * population must never be used as evidence that deep surfaces are absent. */
static unsigned c64_ids[8],c64_swap,c64_bgra,c64_deep,c64_other,c64_last;
static void c64_track(unsigned sid){
    if(!sid || sid==~0u)return;
    for(unsigned i=0;i<8;i++){
        unsigned old=__atomic_load_n(c64_ids+i,__ATOMIC_RELAXED);
        if(old==sid)return;
        if(!old && (__atomic_compare_exchange_n(c64_ids+i,&old,sid,0,
                    __ATOMIC_RELAXED,__ATOMIC_RELAXED) || old==sid))return;
    }
}
static void c64_layer(unsigned format){
    ZB_ADD(c64_swap);
    ZB_SET(c64_last,format);
    if(format==0x42475241u)ZB_ADD(c64_bgra);       /* BGRA */
    else if(format==0x62336138u)ZB_ADD(c64_deep); /* b3a8 */
    else ZB_ADD(c64_other);
}
#if defined(__APPLE__)
extern void *IOSurfaceLookup(uint32_t);
extern uint32_t IOSurfaceGetID(void *);
extern uint32_t IOSurfaceGetPixelFormat(void *);
extern size_t IOSurfaceGetWidth(void *);
extern size_t IOSurfaceGetHeight(void *);
extern size_t IOSurfaceGetBytesPerRow(void *);
static void c64_preferences(const char *proc){
    CFStringRef key=CFSTR("CAEnableDeepFramebuffer");
    CFPropertyListRef value=CFPreferencesCopyAppValue(key,kCFPreferencesCurrentApplication);
    int deep=!value?-1:CFGetTypeID(value)!=CFBooleanGetTypeID()?-2:
        CFBooleanGetValue((CFBooleanRef)value);
    int forced=CFPreferencesAppValueIsForced(key,kCFPreferencesCurrentApplication);
    if(value)CFRelease(value);
    say("manet-z64: proc=%s deep=%d forced=%d\n",proc,deep,forced);
}
/* Read properties once at report time. A surface can be gone by now.
 * Do not lock, map, hold across frames or resolve a SID in the draw hook. */
static void c64_dump(void){
    say("manet-z64: swap=%u BGRA=%u b3a8=%u other=%u last=%08x\n",
        ZB_GET(c64_swap),ZB_GET(c64_bgra),ZB_GET(c64_deep),ZB_GET(c64_other),ZB_GET(c64_last));
    for(unsigned i=0;i<8;i++){
        unsigned sid=ZB_GET(c64_ids[i]);
        if(!sid)continue;
        void *s=IOSurfaceLookup(sid);
        int ok=s && IOSurfaceGetID(s)==sid && IOSurfaceGetWidth(s)==828 &&
            IOSurfaceGetHeight(s)==1792 && IOSurfaceGetBytesPerRow(s)==3328;
        say("manet-z64: swTarget=%u resolved=%d format=%08x\n",
            sid,ok,ok?IOSurfaceGetPixelFormat(s):0);
        if(s)CFRelease(s);
    }
}
#endif
