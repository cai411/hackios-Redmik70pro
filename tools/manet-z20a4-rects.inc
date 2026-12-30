/* Offline candidate. Reuses the board's fixed solid-fill emitter, with
 * the blend factors of its premultiplied texture pass. Target must be
 * the imported linear pixel range, excluding the IOSurface state page. */
static unsigned z20_emit(uint32_t *out,unsigned capacity,const struct z20_scene *scene)
{
    if(!out || !z20_valid(scene) || capacity<59*scene->count)return 0;
    for(unsigned n=0;n<scene->count;n++){
        const struct z20_solid *l=&scene->layers[n];
        uint32_t *p=out+59*n;
        if(c6_direct(p,l->bgra&255,(l->bgra>>8)&255)!=59 ||
           p[13]!=c28_reg(0x8c01,1) || p[14] || p[16]!=0xf03080 || p[18]!=p[16] ||
           p[23]!=c28_reg(0x8c2c,4) || p[27]!=255 || p[31]!=0x61049400 ||
           p[32] || p[34]!=4 || p[43] || p[45]!=0x7003f)return 0;
        p[26]=(l->bgra>>16)&255;
        p[27]=l->bgra>>24;
        p[14]=p[27]==255?0:U_BLEND;
        p[31]=(uint32_t)Z18_COPY_DST;
        p[32]=Z18_COPY_DST>>32;
        p[34]=Z18_WIDTH/16;
        p[43]=((uint32_t)l->y0<<16)|l->x0;
        p[45]=((uint32_t)(l->y1-1)<<16)|(l->x1-1);
    }
    return 59*scene->count;
}
