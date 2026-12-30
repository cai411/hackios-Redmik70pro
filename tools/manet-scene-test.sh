#!/bin/bash
# Exercise the generated scene observer with a mock main loop, not a live device.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp)
trap 'rm -f "$out"' EXIT
{
cat <<'C'
#include <stdbool.h>
#include <assert.h>
typedef int id, SEL;
enum { nil=0, kCFRunLoopDefaultMode=1 };
static unsigned manet_generation, manet_scene_calls;
static int manet_pending, manet_waiting_app=1, manet_waiting_sel=2;
static int slices, calls, attempts, scenario;
static void manet_observe_scene(id, SEL, id, id);
static bool pthread_main_np(void) { return scenario != 5; }
static void manet_scene_event(const char *s,bool a,bool b) {}
static void manet_configure_scene(id a,SEL b,id c,id d) { calls++; }
static void manet_prepare_when_ready(id a, SEL b, unsigned n) {
    assert(a==1 && b==2 && n==51 && manet_pending==1);
    attempts++;
    if(scenario==1 || (scenario==2 && slices==4)) manet_pending=0;
}
static void CFRunLoopRunInMode(int mode,double delay,bool once) {
    assert(mode==1 && delay==0.05 && !once);
    slices++;
    if(scenario==3) manet_pending=0;
    if(scenario==4) manet_generation++;
    if(scenario==6) {
        manet_observe_scene(1,2,3,4);
        manet_pending=0;
    }
}
C
sed -n '/^manet_observe_scene(id /,/^}/p' tmp/libsrc/inject26.var51h-ready.c | sed '1i static void'
cat <<'C'
int main(void) {
    const int expected[][2]={{40,41},{0,1},{4,5},{1,1},{1,1},{0,0},{1,1},{0,0}};
    for(scenario=0;scenario<8;scenario++){
        slices=calls=attempts=0;
        manet_pending=scenario!=7;
        manet_observe_scene(1,2,3,4);
        assert(slices==expected[scenario][0] && attempts==expected[scenario][1]);
        assert(calls==(scenario==6 ? 2 : 1));
    }
}
C
} | cc -Wall -Werror -x c -o "$out" -
"$out"
echo "8 scene observer cases passed"
