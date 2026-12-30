#!/bin/bash
# Simulate the two clock ranges. No hardware accesses.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d)
trap 'rm -f "$out/test" "$out/kernel.h"; rmdir "$out"' EXIT
touch "$out/kernel.h"
cc -I"$out" -Itools -Wall -Werror -x c -o "$out/test" - <<'C'
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
#include <stddef.h>
typedef uintptr_t vm_offset_t;
static uint32_t gcc_mock[0x80000/4], cc_mock[0x9800/4], stage, seconds;
static unsigned maps, failures, lines;
static struct { const char *name; } board={"manet"};
#define hakios_board() (&board)
static void hakios_say(const char *fmt, ...) { (void)fmt; ++lines; }
static bool PE_parse_boot_argn(const char *key, uint32_t *out, size_t size) {
    assert(size==4);
    *out=strcmp(key,"manet_gpu")==0 ? stage : seconds;
    return *out!=0;
}
static vm_offset_t ml_io_map(uint32_t addr, uint32_t len) {
    ++maps;
    if (maps==failures) return 0;
    if (maps==1) {
        assert(addr==0x100000 && len==sizeof(gcc_mock));
        return (uintptr_t)gcc_mock;
    }
    assert(maps==2 && addr==0x3d90000 && len==sizeof(cc_mock));
    return (uintptr_t)cc_mock;
}
#include "manet-a750.h"
static void check(unsigned mode,unsigned timeout,unsigned fail,unsigned count,unsigned logs) {
    stage=mode; seconds=timeout; failures=fail; maps=lines=0;
    manet_a750_init();
    assert(maps==count && lines==logs);
}
int main(void) {
    check(0,60,0,0,0); check(3,60,0,0,0);
    check(2,0,0,0,0); check(2,121,0,0,0);
    check(1,60,0,1,9); check(2,60,0,2,36);
    check(2,60,1,1,1); check(2,60,2,2,10);
    board.name="other"; check(2,60,0,0,0);
}
C
"$out/test"
echo "9 manet A750 clock checks passed"
