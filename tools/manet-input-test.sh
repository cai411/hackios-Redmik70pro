#!/bin/bash
# Run the generated var51i registration logic against simulated HID clients.
set -euo pipefail
cd "$(dirname "$0")/.."
src=tmp/libsrc/inject26.${1:-var51i}-ready.c
out=$(mktemp)
trap 'rm -f "$out"' EXIT
{
cat <<'C'
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
typedef void *dispatch_queue_t;
static int calls, releases, starts, success, unavailable, virtual_posts, direct_posts;
static void *direct_event_client;
static unsigned direct_event_posts;
static void *create(int type) {
    assert(type == (calls%2 ? 3 : 4));
    ++calls;
    return unavailable ? NULL : &calls;
}
#define HID_CLIENT_SIMPLE 4
#define IOHIDEventSystemClientCreateWithType(a,t,b) create(t)
#define IOHIDEventSystemClientScheduleWithDispatchQueue(c,q) assert(c && q)
#define dispatch_queue_create(a,b) (&calls)
#define make_service(c,n,p,u,d) ((d && calls==success) ? &success : NULL)
#define sleep(t) ((void)0)
#define usleep(t) ((void)0)
#define mach_absolute_time() 1ULL
#define say(...) ((void)0)
#define CFRelease(c) (++releases)
#define orientation_start(c) ((void)0)
#define motion_start(c) ((void)0)
#define gyro_start(c) ((void)0)
#define dispatch_semaphore_signal(s) ((void)0)
#define script_start(s,b) (++starts)
static void *run(void) {
    int types[]={4,3};
    void *client=NULL,*screen=NULL,*buttons=NULL;
    (void)buttons;
C
sed -n '/dispatch_queue_t queue = dispatch_queue_create("hakios.input"/,/input: reader start/{ /input: reader start/!p; }' "$src"
cat <<'C'
    assert(screen || direct_event_client);
    typedef int Boolean;
    struct event { int type; } event={0}, *t=&event;
    uint64_t read_at=1, after=0;
    (void)after;
    enum { HAKIOS_TOUCH_MOVE=1 };
#define IOHIDVirtualServiceClientDispatchEvent(s,h) (++virtual_posts)
#define IOHIDEventSystemClientDispatchEvent(c,h) (++direct_posts)
C
sed -n '/Boolean ok = IOHIDVirtualServiceClientDispatchEvent(screen, hand)/,/CFRelease(hand)/{ /CFRelease(hand)/!p; }' "$src" | sed '1i if (screen != NULL) {'
cat <<'C'
    return &calls;
}
int main(void) {
    for(int i=0;i<4;i++){
        calls=releases=starts=virtual_posts=direct_posts=0;
        direct_event_client=NULL;
        success=i==0 ? 1 : i==1 ? 8 : 0;
        unavailable=i==3;
        assert((run()!=NULL)==!unavailable);
        assert(calls==(success ? success : 9));
        assert(releases==(success ? success-1 : unavailable ? 0 : 8));
        assert(starts==!!success && virtual_posts==!!success && direct_posts==(i==2));
    }
}
C
} | cc -Wall -Werror -Wno-unused-variable -x c -o "$out" -
"$out"
echo "4 HID routing cases passed"
