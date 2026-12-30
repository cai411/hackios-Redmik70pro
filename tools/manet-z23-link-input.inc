/* Called only on the HID reader thread after releasing touch_lock. No
 * message send to an ObjC object, waits, or dispatch_sync on this path. */
struct z23_contacts { unsigned mask; uint64_t renewal; };
static void z23_release_contacts(struct z23_contacts *s){
    if(s->mask)notify_post("org.manet.up23");
    s->mask=0;s->renewal=0;
}
static void z23_contact(struct z23_contacts *s,unsigned type,unsigned finger,uint64_t now){
    if(finger>=MAX_FINGERS || finger>=32)return;
    unsigned bit=1u<<finger;
    if(type==HAKIOS_TOUCH_DOWN){
        if(s->mask&bit)return;
        s->mask|=bit;
        s->renewal=now;
        notify_post("org.manet.down23");
    }else if(type==HAKIOS_TOUCH_MOVE && (s->mask&bit)){
        /* Send at most four requests per second during continuous motion. */
        if(now>=s->renewal && now-s->renewal>=250000){
            s->renewal=now;
            notify_post("org.manet.move23");
        }
    }else if(type==HAKIOS_TOUCH_UP && (s->mask&bit)){
        if(s->mask==bit)z23_release_contacts(s);
        else s->mask&=~bit;
    }
}
