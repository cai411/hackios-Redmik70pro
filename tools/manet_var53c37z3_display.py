"""Preserve contiguous horizontal CA rows and their fractional coordinates."""


def stage(s):
    def edit(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError(old)
        s = s.replace(old, new)

    edit('count<Z2_N ||', 'count!=Z2_N ||')
    edit('width>4096 || height>4096', 'width>4096 || height>Z2_H')
    edit('pitch,packed,x0,y0,x1,y1;', 'pitch,crop,x0,y0,x1,y1;')
    edit('''    unsigned packed=width>Z2_W || height>Z2_H;
    memset(z2_data.mask,0,sizeof(z2_data.mask));
    if(!packed)for(unsigned j=0;j<height;j++)
        memcpy(z2_data.mask+j*Z2_W,mask+j*pitch,width);''', '')

    a = s.index('        lastx=tx;lasty=ty;')
    b = s.index('        z2_data.uv[i]=uv;', a)
    s = s[:a] + r'''        if(ty!=firsty || tx<lastx)goto invalid;
        lastx=tx;lasty=ty;
        z2_data.uv[i]=tx;
    }
    /* Include both bilinear neighbours. Retain the native pitch when reading
     * and rebase only by a whole texel in the dedicated staging buffer. */
    if(lastx-firstx<16u*256u)goto invalid;
    unsigned copied=width<Z2_W?width:Z2_W;
    unsigned left=firstx>>8,right=(lastx+255u)>>8;
    if(right-left>=copied || right>=width)goto invalid;
    unsigned spare=(copied-1-(right-left))/2;
    unsigned crop=left>spare?left-spare:0;
    if(crop>width-copied)crop=width-copied;
    memset(z2_data.mask,0,sizeof(z2_data.mask));
    for(unsigned j=0;j<height;j++)
        memcpy(z2_data.mask+j*Z2_W,mask+j*pitch+crop,copied);
    for(unsigned i=0;i<Z2_N;i++){
        uint32_t uv=(z2_data.uv[i]-(crop<<8))|(firsty<<16);
        if(!z2_valid(uv))goto invalid;
''' + s[b:]
    edit('pitch,packed,firstx,firsty,lastx,lasty};', 'pitch,crop,firstx,firsty,lastx,lasty};')
    edit('c.pitch,c.packed,c.x0,c.y0,c.x1,c.y1);', r'''c.pitch,0u,c.x0,c.y0,c.x1,c.y1);
    say("manet-z3: crop x=%u w=%u\n",c.crop,c.width<Z2_W?c.width:Z2_W);''')
    return s
