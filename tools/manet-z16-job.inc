    struct z16_input *input=&slot->atlas;
    static uint32_t texture[V_WORDS], background[V_WORDS];
    unsigned retained=0,cleared=0;
    if(!input->n || input->n>Z16_N)return false;
    unsigned delta=z16_layers(input,texture,background,&retained,&cleared);
    memcpy((void *)fg,texture,sizeof(texture));
    memcpy((void *)out,background,sizeof(background));
