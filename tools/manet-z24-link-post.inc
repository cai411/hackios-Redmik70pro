/* backboardd posts from several queues. Count accepted posts independently
 * of SpringBoard callbacks without adding IO to the touch reader thread. */
static unsigned z24_posts[5],z24_post_errors;
static void z24_post(unsigned i,const char *name){
    if(notify_post(name))
        __atomic_fetch_or(&z24_post_errors,1u<<i,__ATOMIC_RELAXED);
    else __atomic_fetch_add(&z24_posts[i],1u,__ATOMIC_RELAXED);
}
static void z24_finish(void){
    unsigned rc=notify_post("org.manet.finish24");
    say("manet-z24w: posted warm=%u drag=%u down=%u move=%u up=%u errors=%u finish=%u\n",
        ZB_GET(z24_posts[0]),ZB_GET(z24_posts[1]),ZB_GET(z24_posts[2]),
        ZB_GET(z24_posts[3]),ZB_GET(z24_posts[4]),ZB_GET(z24_post_errors),rc);
}
