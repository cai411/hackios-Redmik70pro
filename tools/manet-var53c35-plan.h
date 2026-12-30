/* 52 pairs of CPU-only chunks, then 24 single GPU candidates. */
static unsigned manetChunk35(unsigned group,unsigned *cursor,unsigned *rows)
{
    unsigned ticket=__atomic_fetch_add(cursor,1u,__ATOMIC_RELAXED);
    if(group>26 || ticket>=76)return 3200;
    unsigned first=group*100;
    *rows=ticket<52?50:25;
    if(ticket>=52)return first+25*(ticket-52);
    unsigned y=ticket*50;
    return y<first?y:y+600;
}
