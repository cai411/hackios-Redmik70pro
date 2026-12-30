/* Shared cursor visits all 112 ordinary chunks before the 16 target chunks. */
static unsigned manetChunk34(unsigned group,unsigned *cursor)
{
    unsigned ticket=__atomic_fetch_add(cursor,1u,__ATOMIC_RELAXED);
    if(group>28 || ticket>=128)return 3200;
    unsigned first=group*100;
    if(ticket>=112)return first+25*(ticket-112);
    unsigned y=ticket*25;
    return y<first?y:y+400;
}
