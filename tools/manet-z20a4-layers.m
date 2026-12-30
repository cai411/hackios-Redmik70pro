// Snapshot only a static, flat tree of ordinary solid CALayers. A refusal
// leaves the scene untouched so the caller can keep its CARenderer path.
#import <QuartzCore/QuartzCore.h>
#import <CoreGraphics/CoreGraphics.h>
#include <math.h>
#include <stdbool.h>
#include "manet-z20a4-solid.h"

static bool unit20(CGFloat component)
{
    return isfinite(component) && component>=0 && component<=1;
}

static bool paint20(CALayer *layer,CGColorSpaceRef rgb,uint32_t *out)
{
    CGColorRef color=layer.backgroundColor;
    if(!color || !unit20(layer.opacity) || !layer.opacity ||
       CGColorGetPattern(color) || !CGColorGetColorSpace(color))return false;
    CGColorRef mapped=CGColorCreateCopyByMatchingToColorSpace(rgb,
        kCGRenderingIntentRelativeColorimetric,color,NULL);
    if(!mapped)return false;
    const CGFloat *v=CGColorGetComponents(mapped);
    bool valid=CGColorGetNumberOfComponents(mapped)==4 && v &&
               unit20(v[0]) && unit20(v[1]) && unit20(v[2]) && unit20(v[3]);
    if(valid) {
        CGFloat a=255*v[3]*layer.opacity;
        *out=((uint32_t)lround(a)<<24)|((uint32_t)lround(a*v[0])<<16)|
             ((uint32_t)lround(a*v[1])<<8)|(uint32_t)lround(a*v[2]);
    }
    CGColorRelease(mapped);
    return valid;
}

static bool rect20(CALayer *layer,CGColorSpaceRef rgb,struct z20_solid *dst)
{
    if(![layer isMemberOfClass:CALayer.class] || layer.hidden || layer.mask ||
       layer.delegate || layer.contents || layer.animationKeys.count ||
       layer.zPosition!=0 || layer.cornerRadius!=0 || layer.shadowOpacity!=0 ||
       layer.borderWidth!=0 || layer.shouldRasterize || layer.geometryFlipped ||
       !CATransform3DIsIdentity(layer.transform) ||
       !CATransform3DIsIdentity(layer.sublayerTransform) ||
       !CGPointEqualToPoint(layer.bounds.origin,CGPointZero))return false;
    CGRect f=layer.frame;
    CGFloat x=f.origin.x,y=f.origin.y,w=f.size.width,h=f.size.height;
    if(!isfinite(x)||!isfinite(y)||!isfinite(w)||!isfinite(h)||
       x<0 || y<0 || w<=0 || h<=0 || x+w>Z20_VISIBLE || y+h>1792 ||
       floor(x)!=x || floor(y)!=y || floor(w)!=w || floor(h)!=h)return false;
    dst->x0=(uint16_t)x;dst->y0=(uint16_t)y;
    dst->x1=(uint16_t)(x+w);dst->y1=(uint16_t)(y+h);
    return paint20(layer,rgb,&dst->bgra);
}

bool manet_z20_snapshot(CALayer *root,struct z20_scene *out)
{
    if(!out || !root || root.superlayer || root.opacity!=1)return false;
    NSArray<CALayer *> *children=[root.sublayers copy];
    if(children.count>=Z20_SOLIDS)return false;
    CGColorSpaceRef rgb=CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    if(!rgb)return false;
    struct z20_scene temp={.count=1};
    @try {
        if(!rect20(root,rgb,&temp.layers[0]))return false;
        for(CALayer *layer in children) {
            if(layer.superlayer!=root || layer.sublayers.count ||
               !rect20(layer,rgb,&temp.layers[temp.count]))return false;
            temp.count++;
        }
        if(!z20_valid(&temp))return false;
        *out=temp;
        return true;
    } @finally {CGColorSpaceRelease(rgb);}
}
