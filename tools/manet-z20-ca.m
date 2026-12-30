// Standalone QuartzCore client in the late-loaded Metal bundle. Does not
// publish a system device, alter the active screen, or count timer refreshes.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <QuartzCore/QuartzCore.h>
#import <IOSurface/IOSurfaceRef.h>
#include <stdint.h>
typedef void (*Log)(const char *, ...);
extern size_t native_bridge_metal_status(char *,size_t);
extern uint64_t native_bridge_metal_first_problem(char *,size_t);
extern const char *nmb_last_error(void);

enum { Width=828, Height=1792, Row=3328 };

static void report(Log log,const char *step) {
    char status[200]={0}, why[224]={0};
    native_bridge_metal_status(status,sizeof(status));
    uint64_t count=native_bridge_metal_first_problem(why,sizeof(why));
    log("manet-z20: step=%s status=%.186s\n",step,status);
    if(count)log("manet-z20: problems=%llu first=%.210s\n",(unsigned long long)count,why);
}

static void color(CALayer *layer, CGFloat r,CGFloat g,CGFloat b) {
    CGColorSpaceRef space=CGColorSpaceCreateDeviceRGB();
    CGColorRef value=CGColorCreate(space,(CGFloat[]){r,g,b,1});
    layer.backgroundColor=value;
    CGColorRelease(value);
    CGColorSpaceRelease(space);
}

static void compose(CALayer *tree,id<MTLTexture> target,id<MTLCommandQueue> queue,Log log) {
    if(!target || target.device!=queue.device || target.width!=Width || target.height!=Height ||
       target.pixelFormat!=MTLPixelFormatBGRA8Unorm || !(target.usage&MTLTextureUsageRenderTarget)) {
        log("manet-z20: invalid target\n");return;
    }
    CARenderer *renderer=[CARenderer rendererWithMTLTexture:target
        options:@{kCARendererMetalCommandQueue:queue}];
    if(!renderer){log("manet-z20: renderer refused\n");return;}
    renderer.layer=tree;
    renderer.bounds=tree.bounds;
    [CATransaction flush];
    report(log,"renderer");
    [renderer beginFrameAtTime:CACurrentMediaTime() timeStamp:NULL];
    @try {
        [renderer addUpdateRect:renderer.bounds];
        [renderer render];
    } @finally {
        [renderer endFrame];
    }
    report(log,"encoded");
    id<MTLCommandBuffer> tail=[queue commandBuffer];
    if(!tail){log("manet-z20: tail refused\n");return;}
    [tail commit];
    [tail waitUntilCompleted];
    log("manet-z20: tail=%u error=%.140s\n",(unsigned)tail.status,tail.error.localizedDescription.UTF8String?:"-");
    if(tail.status!=MTLCommandBufferStatusCompleted || tail.error)return;
    // Queue retirement alone cannot prove that CARenderer produced the pixels.
    NSMutableData *storage=[NSMutableData dataWithLength:Row*Height];
    uint8_t *bytes=storage.mutableBytes;
    if(!bytes)return;
    memset(bytes,0xa7,storage.length);
    [target getBytes:bytes bytesPerRow:Row fromRegion:MTLRegionMake2D(0,0,Width,Height) mipmapLevel:0];
    unsigned bad=0,pad=0,hash=2166136261u;
    for(unsigned y=0;y<Height;y++){
        for(unsigned x=0;x<Width;x++){
            const uint8_t *p=bytes+y*Row+x*4;
            int red=x<Width/2,blend=y>=Height/4 && y<Height*3/4;
            int v=blend?128:255;
            bad+=abs(p[0]-(red?0:v))>2 || abs(p[1]-(blend?128:0))>2 ||
                 abs(p[2]-(red?v:0))>2 || p[3]!=255;
            for(unsigned k=0;k<4;k++)hash=(hash^p[k])*16777619u;
        }
        for(unsigned x=Width*4;x<Row;x++)pad+=bytes[y*Row+x]!=0xa7;
    }
    log("manet-z20: offscreen pixels=%u bad=%u padding=%u hash=%08x\n",Width*Height,bad,pad,hash);
}

void manet_z20_layers(id<MTLCommandQueue> queue,Log log) {
    @autoreleasepool { @try {
        id<MTLDevice> device=queue.device;
        log("manet-z20: begin offscreen=%ux%u row=%u\n",Width,Height,Row);
        MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm
            width:Width height:Height mipmapped:NO];
        d.storageMode=MTLStorageModeShared;
        d.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
        NSDictionary *options=@{
            (__bridge NSString *)kIOSurfaceWidth:@(Width),(__bridge NSString *)kIOSurfaceHeight:@(Height),
            (__bridge NSString *)kIOSurfaceBytesPerRow:@(Row),(__bridge NSString *)kIOSurfaceBytesPerElement:@4,
            (__bridge NSString *)kIOSurfacePixelFormat:@(0x42475241u)
        };
        IOSurfaceRef surface=IOSurfaceCreate((__bridge CFDictionaryRef)options);
        id<MTLTexture> target=nil;
        @try {
            if(surface && IOSurfaceGetWidth(surface)==Width && IOSurfaceGetHeight(surface)==Height &&
               IOSurfaceGetBytesPerRow(surface)==Row && IOSurfaceGetAllocSize(surface)>=Row*Height)
                target=[device newTextureWithDescriptor:d iosurface:surface plane:0];
            log("manet-z20: surface=%u imported=%d\n",surface?IOSurfaceGetID(surface):0,!!target);
        } @finally { if(surface)CFRelease(surface); }
        if(!target) {
            log("manet-z20: offscreen only, import unavailable %.150s\n",nmb_last_error()?:"-");
            target=[device newTextureWithDescriptor:d];
        }
        if(!target){log("manet-z20: no texture %.160s\n",nmb_last_error()?:"-");return;}
        CALayer *tree=[CALayer layer],*left=[CALayer layer],*band=[CALayer layer];
        tree.frame=CGRectMake(0,0,Width,Height);
        left.frame=CGRectMake(0,0,Width/2,Height);
        band.frame=CGRectMake(0,Height/4,Width,Height/2);
        color(tree,0,0,1);color(left,1,0,0);color(band,0,1,0);
        band.opacity=0.5f;
        [tree addSublayer:left];[tree addSublayer:band];
        compose(tree,target,queue,log);
    } @catch(NSException *err) {
        log("manet-z20: exception=%.60s reason=%.155s\n",err.name.UTF8String,err.reason.UTF8String);
    } @finally { report(log,"end"); } }
}
