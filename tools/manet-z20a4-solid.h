/* Bounded, back-to-front, premultiplied BGRA solid layers. Coordinates
 * are half-open integer pixel edges. No address, stride or command fields
 * are supplied by the producer. The first rectangle initializes all pixels.
 * A texture, transform, mask or filter needs a different path. */
#pragma once
#include <stdint.h>
#define Z20_VISIBLE 828u
#define Z20_SOLIDS 3u
struct z20_solid {
    uint16_t x0,y0,x1,y1;
    uint32_t bgra;
};
struct z20_scene {
    uint32_t count;
    struct z20_solid layers[Z20_SOLIDS];
};
#define Z20_PAINT 0x5a200004u
struct z20_request {
    uint32_t queue,sid;
    struct z20_scene scene;
};
static inline int z20_valid(const struct z20_scene *scene)
{
    if(!scene || !scene->count || scene->count>Z20_SOLIDS)return 0;
    for(unsigned n=0;n<Z20_SOLIDS;n++){
        const struct z20_solid *l=&scene->layers[n];
        if(n>=scene->count){
            if(l->x0 || l->x1 || l->y0 || l->y1 || l->bgra)return 0;
            continue;
        }
        if(l->x0>=l->x1 || l->x1>Z20_VISIBLE ||
           l->y0>=l->y1 || l->y1>1792u)return 0;
        unsigned alpha=l->bgra>>24;
        if(!alpha || (l->bgra&255)>alpha || ((l->bgra>>8)&255)>alpha ||
           ((l->bgra>>16)&255)>alpha)return 0;
        if(!n && (l->x0 || l->y0 || l->x1!=Z20_VISIBLE || l->y1!=1792 || alpha!=255))
            return 0;
    }
    return 1;
}
