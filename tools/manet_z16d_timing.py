"""Record the existing automated HID event times on the desktop clock."""


def instrument(src):
    def insert(key, replacement):
        nonlocal src
        if src.count(key) != 1:
            raise ValueError(key)
        src = src.replace(key, replacement)

    key = 'static unsigned downE,moveE,upE,failE;'
    insert(key, key + '''
/* One immutable record per successful test DOWN/UP. No extra clock reads,
 * allocations or logging on the reader. The existing utility queue emits
 * the samples after the stream finishes. */
struct zd_hid {
    uint64_t posted, read_at, start, end;
    unsigned valid;
};
static struct zd_hid zd_events[8];
''')
    key = '        if(!ok)failures36++;'
    insert(key, '''        if (ok && read_at && t->finger == 9 &&
            (t->type == HAKIOS_TOUCH_DOWN || t->type == HAKIOS_TOUCH_UP)) {
            unsigned up = t->type == HAKIOS_TOUCH_UP;
            unsigned index = up ? upE : downE;
            if (index && index <= 4) {
                struct zd_hid *e = &zd_events[(index - 1) * 2 + up];
                e->posted = t->time;
                e->read_at = read_at;
                e->start = before;
                e->end = after;
                __atomic_store_n(&e->valid, 1, __ATOMIC_RELEASE);
            }
        }
''' + key)
    key = '        zb_stop();'
    insert(key, key + r'''
        for (unsigned i = 0; i < 8; i++) {
            const struct zd_hid *e = &zd_events[i];
            if (timebase.denom && __atomic_load_n(&e->valid, __ATOMIC_ACQUIRE))
                say("manet-z16d: hid p=%u posted=%llu read=%llu start=%llu end=%llu\n",
                    i + 2, micros(e->posted), micros(e->read_at), micros(e->start), micros(e->end));
        }''')
    return src
