    for (unsigned i=0;i<V_WORDS;i++) hash=(hash^background[i])*16777619u;
    if (!c33_wait(a,from+77,0x3800+seq)) return false;
    *head=from+77;
    uint64_t retired=c22_now();
    c30_sync(fg,V_WORDS+256);
    c30_sync(out,V_WORDS+256);
    unsigned bad=0,guard=0,changed=0;
    guard += memcmp((const void *)fg,texture,sizeof(texture)) != 0;
    memcpy(slot->result,(const void *)out,sizeof(slot->result));
    for (unsigned i=0;i<V_WORDS;i++) {
        bad+=slot->result[i]!=input->now[i];
        changed+=slot->result[i]!=background[i];
    }
    unsigned digest=2166136261u;
    for (unsigned i=0;i<V_WORDS;i++) digest=(digest^slot->result[i])*16777619u;
