#import <Metal/Metal.h>
#import <IOKit/IOKitLib.h>
#import <objc/runtime.h>
#include <dlfcn.h>
#include <unistd.h>

// Invoked once on a utility queue after the existing automated input capture.
typedef void (*Log)(const char *, ...);
static void triangle(id<MTLDevice> d, Log log) {
    NSError *error = nil;
    NSString *src = @"#include <metal_stdlib>\nusing namespace metal;\n"
        @"vertex float4 vs(uint i [[vertex_id]]) { const float2 p[3] = {float2(-.75,-.75),float2(.75,-.75),float2(0,.75)};return float4(p[i],0,1);}"
        @"fragment float4 fs(){return float4(1,0,0,1);}";
    id<MTLLibrary> lib = [d newLibraryWithSource:src options:nil error:&error];
    if (!lib) {log("manet-z6: library failed %s\n",error.localizedDescription.UTF8String);return;}
    MTLRenderPipelineDescriptor *pd = [NSClassFromString(@"MTLRenderPipelineDescriptor") new];
    pd.vertexFunction = [lib newFunctionWithName:@"vs"];
    pd.fragmentFunction = [lib newFunctionWithName:@"fs"];
    pd.colorAttachments[0].pixelFormat = MTLPixelFormatBGRA8Unorm;
    if (!pd.vertexFunction || !pd.fragmentFunction) {log("manet-z6: functions failed\n");return;}
    id<MTLRenderPipelineState> ps = [d newRenderPipelineStateWithDescriptor:pd error:&error];
    if (!ps) {log("manet-z6: pipeline failed %s\n",error.localizedDescription.UTF8String);return;}
    MTLTextureDescriptor *td = [NSClassFromString(@"MTLTextureDescriptor") texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm width:64 height:64 mipmapped:NO];
    td.usage = MTLTextureUsageRenderTarget;
    td.storageMode = MTLStorageModeShared;
    id<MTLTexture> t = [d newTextureWithDescriptor:td];
    MTLRenderPassDescriptor *rp = [NSClassFromString(@"MTLRenderPassDescriptor") renderPassDescriptor];
    rp.colorAttachments[0].texture = t;
    rp.colorAttachments[0].loadAction = MTLLoadActionClear;
    rp.colorAttachments[0].storeAction = MTLStoreActionStore;
    rp.colorAttachments[0].clearColor = (MTLClearColor){0,0,1,1};
    id<MTLCommandQueue> q = [d newCommandQueue];
    id<MTLCommandBuffer> b = [q commandBuffer];
    if (!t || !b || !rp) {log("manet-z6: resources failed\n");return;}
    id<MTLRenderCommandEncoder> e = [b renderCommandEncoderWithDescriptor:rp];
    if (!e) {log("manet-z6: encoder failed\n");return;}
    [e setRenderPipelineState:ps];
    [e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
    [e endEncoding];
    [b commit];
    for(int i=0;i<2000 && b.status<MTLCommandBufferStatusCompleted;i++) usleep(1000);
    log("manet-z6: status=%lu\n",(unsigned long)b.status);
    if (b.status!=MTLCommandBufferStatusCompleted) return;
    uint32_t px[4096]={0};
    [t getBytes:px bytesPerRow:256 fromRegion:MTLRegionMake2D(0,0,64,64) mipmapLevel:0];
    unsigned bad=0, red=0;
    for(int y=0;y<64;y++)for(int x=0;x<64;x++){
        // Screen-space vertices (32,8), (8,56), (56,56). No centres on edges.
        int inside=y<56 && 2*abs(2*x-63)<2*y-15;
        red+=px[y*64+x]==0xffff0000;
        bad+=px[y*64+x]!=(inside?0xffff0000:0xff0000ff);
    }
    log("manet-z6: triangle red=%u bad=%u\n",red,bad);
}

void z6_probe(Log log) {
    @autoreleasepool { @try {
        const char *names[]={"AGXAccelerator","IOAccelerator","HakiosGPU"};
        for(unsigned i=0;i<3;i++){
            io_service_t s=IOServiceGetMatchingService(0,IOServiceMatching(names[i]));
            log("manet-z6: %s=%u\n",names[i],!!s);
            if(s) IOObjectRelease(s);
        }
        void *h=dlopen("/System/Library/Frameworks/Metal.framework/Metal",RTLD_NOW|RTLD_LOCAL);
        id<MTLDevice> (*create)(void)=h?dlsym(h,"MTLCreateSystemDefaultDevice"):NULL;
        log("manet-z6: framework=%u create=%u\n",!!h,!!create);
        if(!create)return;
        id<MTLDevice> d=create();
        log("manet-z6: device=%u class=%s name=%s\n",!!d,d?object_getClassName(d):"-",d?d.name.UTF8String:"-");
        if(d && [d isKindOfClass:NSClassFromString(@"NMV2MetalDevice")]) triangle(d,log);
        else log("manet-z6: skip no-native-device\n");
    } @catch(NSException *ex) {log("manet-z6: exception %s\n",ex.name.UTF8String);} }
}
