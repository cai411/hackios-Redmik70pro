/* Schedule on backboardd's utility queue, not on the HID or display thread.
 * The read-only signal is valid only on this boot's registered reader fd. */
static void z6_start(void *);
static void z16_ready(void *opaque)
{
    static unsigned attempts;
    unsigned phase=0;
    int fd=(int)(intptr_t)opaque;
    if (ioctl(fd,_IOR('H',41,unsigned),&phase)!=0 || ++attempts>580) {
        say("manet-z16u: no display window\n");
        return;
    }
    if (phase==1) {
        z6_start(NULL);
        return;
    }
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,NSEC_PER_SEC/2),
                     dispatch_get_global_queue(QOS_CLASS_UTILITY,0),opaque,z16_ready);
}
