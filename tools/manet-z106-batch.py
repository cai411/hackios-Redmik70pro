"""Batch coverage accounting only while a synchronous whole-layer worker owns it."""


def attach(parts):
    def edit(name, old, new):
        key = 'manet-z' + name + '.inc'
        if parts[key].count(old.encode()) != 1:
            raise ValueError((key, old))
        parts[key] = parts[key].replace(old.encode(), new.encode())

    layer = '100-layer'
    dispatch = '50-dispatch'
    anchor = 'static unsigned c101_direct;'
    edit(layer, anchor, anchor + r'''
/* c100_finish runs after the synchronous worker join. The batch owns
 * only counts, never pixels. Use the original trace if a callback nests. */
struct c106_counts {
    struct c101_trace *trace;
    unsigned spans,blank,covered;
};
static _Thread_local struct c106_counts *c106_local;
static unsigned c106_groups,c106_spans,c106_blank,c106_covered;
static struct c106_counts *c106_enter(struct c50_tag t,struct c106_counts *b){
    struct c106_counts *outer=c106_local;
    c106_local=NULL;
    if(t.phase76==4 && !t.desktop && t.polygon && t.polygon==ZB_GET(c100_owner)){
        struct c101_trace *a=c101_now;
        if(a && a->poly==t.polygon && a->task==t.task){
            b->trace=a;c106_local=b;
        }
    }
    return outer;
}
static void c106_leave(struct c106_counts *b,struct c106_counts *outer){
    c106_local=outer;
    if(!b->spans)return;
    C76_ADD(b->trace->covered,b->covered);
    if(b->blank)C76_ADD(b->trace->blank,b->blank);
    ZB_ADD(c106_groups);C76_ADD(c106_spans,b->spans);
    C76_ADD(c106_covered,b->covered);
    if(b->blank)C76_ADD(c106_blank,b->blank);
}''')
    anchor = '    unsigned pos=y*CA23_PITCH+x,kind=C88_COPY;'
    edit(layer, anchor, anchor + r'''
    struct c106_counts *batch=c106_local;
    if(batch && (batch->trace!=c101_now || batch->trace->poly!=t.polygon ||
                 batch->trace->task!=t.task))batch=NULL;''')
    edit(layer, '        C76_ADD(c101_now->blank,n);',
         '        if(batch)batch->blank+=n;else C76_ADD(c101_now->blank,n);')
    edit(layer, '    C76_ADD(c101_now->covered,n);',
         '''    if(batch){batch->spans++;batch->covered+=n;}
    else C76_ADD(c101_now->covered,n);''')
    anchor = 'static void c101_dump(void){'
    edit(layer, anchor, anchor + r'''
    say("manet-z106b: groups=%u spans=%u blank=%u covered=%u\n",
        c106_groups,c106_spans,c106_blank,c106_covered);''')
    edit(dispatch, '    zc_ref15(block,index);', '''    struct c106_counts batch106={0};
    struct c106_counts *outer106=c106_enter(t,&batch106);
    zc_ref15(block,index);
    c106_leave(&batch106,outer106);''')
    return parts
