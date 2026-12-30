#ifndef MANET_STARTUP_H
#define MANET_STARTUP_H
#include <stdint.h>
#include <stddef.h>
enum target { START_WAIT, START_IOS, START_ANDROID, START_DIAG, START_INVALID };
enum key { KEY_IDLE, KEY_UP, KEY_DOWN, KEY_POWER, KEY_USB_TAKEOVER };
enum pixel_order { GOP_BGRX, GOP_RGBX };
struct startup_fb {
    volatile uint32_t *pixels;
    size_t bytes;
    uint32_t width, height, stride_bytes;
    enum pixel_order order;
};
struct startup {
    struct startup_fb fb;
    const char *ios_badge, *android_badge, *loader, *kernel, *controls;
    unsigned enabled; /* bits 0/1/2 = iOS, Android, diagnostics */
    unsigned choice, seconds, last_percent;
    uint64_t since_ms;
    enum target result;
};
/* Initialize fb, labels and enabled first. Set timeout=0 for manual mode.
   Labels are ASCII strings owned by caller. Send debounced press edges only. */
int startup_open(struct startup *m, uint64_t now_ms, unsigned timeout);
/* Caller has validated the framebuffer with startup_open. */
void startup_status(struct startup *m, const char *heading, const char *hint);
void startup_update(struct startup *m, const char *ios_badge, const char *message);
enum target startup_step(struct startup *m, uint64_t now_ms, enum key event);
#endif
