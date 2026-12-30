/* Host-only first exchange. Do not infer liveness from an old ring entry. */
static bool b6b_live(struct b53 *b)
{
    volatile const uint32_t *g=b->gmu;
    return b->ready() && b->owns_reset() && !g[0x16000/4] &&
        (g[0x16070/4]&0xfff)==0x100 && (g[0x16600/4]&1) && g[0x16618/4]==1;
}
static bool b53_query(struct b53 *b)
{
    volatile uint32_t *h=b->hfi,*cmd=h+6,*msg=h+18,*tx=h+212,*rx=h+1236;
    const uint32_t req=0x10030c;
    if(b->alias_bytes!=16384 || !b6b_live(b) ||
       cmd[10] || cmd[11] || msg[10] || msg[11])return false;
    for(unsigned i=0;i<4;i++)if(tx[i] || rx[i])return false;
    tx[0]=req;tx[1]=125;tx[2]=0;tx[3]=0xfafafafa;
    b->sync();
    if(!b6b_live(b) || cmd[10] || cmd[11] || msg[10] || msg[11] ||
       tx[0]!=req || tx[1]!=125 || tx[2] || tx[3]!=0xfafafafa)return false;
    cmd[11]=4;
    b->sync();
    if(!b6b_live(b))return false;
    b->gmu[0x16650/4]=1;
    b->sync();
    for(unsigned i=0;i<5000;i++){
        if(!b6b_live(b))return false;
        unsigned w=msg[11];
        if(w){
            b->sync();
            if(w!=4 || !b6b_live(b) || msg[10] || cmd[10]!=4 || cmd[11]!=4 ||
               (rx[0]&0xfff00)!=0x10400 || rx[1]!=req || rx[3])return false;
            uint32_t v=rx[2];
            b->sync();
            if(!b6b_live(b) || msg[11]!=w || msg[10] || rx[2]!=v ||
               rx[1]!=req || rx[3] || (rx[0]&0xfff00)!=0x10400)return false;
            msg[10]=4;
            b->sync();
            if(!b6b_live(b))return false;
            b->value=v;
            return true;
        }
        b->wait100us();
    }
    return false;
}
