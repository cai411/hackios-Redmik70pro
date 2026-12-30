"""Retry busy horizontal color-transform rows once without waiting."""


def attach(parts):
    key = 'manet-z59-cache.inc'
    source = parts[key]

    def edit(old, new):
        nonlocal source
        needle = old.encode()
        if source.count(needle) != 1:
            raise ValueError((key, old))
        source = source.replace(needle, new.encode())

    for phase in (94, 95):
        prefix = f'c{phase}'
        table = f'static struct c59_entry {prefix}_entries[256];'
        edit(table, table + f'''
static struct c59_entry c105_overflow{phase}[64];
static unsigned c105_extra{phase},c105_hits{phase};''')
        # Only choose a second entry when the first is locked. Both entries
        # use the original full input comparison, audit cadence and stop flag.
        busy = f'if(!zb_lock(&e->lock)){{ZB_ADD({prefix}_busy);ref(d,s,n,m);return;}}'
        edit('    ' + busy, f'''    int extra=!zb_lock(&e->lock);
    if(extra){{
        e=c105_overflow{phase}+(((hash ^ s[n/4])*2246822519u)>>26);
        {busy}
        ZB_ADD(c105_extra{phase});
    }}''')
        hit = f'memcpy(d,e->output,n*4);ZB_ADD({prefix}_hits);'
        edit(hit, hit + f'if(extra)ZB_ADD(c105_hits{phase});')

    dump = 'static void c59_dump(void){'
    edit(dump, dump + r'''
    say("manet-z105m: extra94=%u hits94=%u extra95=%u hits95=%u\n",
        c105_extra94,c105_hits94,c105_extra95,c105_hits95);''')
    parts[key] = source
    return parts
