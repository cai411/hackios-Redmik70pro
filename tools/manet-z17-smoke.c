/* Run after the private NativeMetal test has released its buffers and queue. */
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan_core.h>
#include <dlfcn.h>
#include <string.h>
#include <stdint.h>

typedef void (*Log)(const char *,...);
extern uint64_t manet_zf1_now(void);

static int check_buffer(VkDevice dev,PFN_vkGetDeviceProcAddr get,
                        const VkPhysicalDeviceMemoryProperties *props,Log log)
{
#define FN(n) PFN_##n n=(PFN_##n)get(dev,#n); if(!n){log("manet-z17: missing " #n "\n");return 0;}
    FN(vkCreateBuffer)
    FN(vkDestroyBuffer)
    FN(vkGetBufferMemoryRequirements)
    FN(vkAllocateMemory)
    FN(vkFreeMemory)
    FN(vkBindBufferMemory)
    FN(vkMapMemory)
    FN(vkUnmapMemory)
#undef FN
    enum { bytes=16384 };
    VkBufferCreateInfo desc={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
        .size=bytes,.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT,
        .sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    VkBuffer b=VK_NULL_HANDLE;
    VkDeviceMemory mem=VK_NULL_HANDLE;
    VkResult rc=vkCreateBuffer(dev,&desc,NULL,&b);
    if(rc!=VK_SUCCESS || !b){log("manet-z17: create_buffer=%d\n",rc);return 0;}
    VkMemoryRequirements need={0};
    vkGetBufferMemoryRequirements(dev,b,&need);
    uint32_t idx=0;
    const unsigned bits=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    while(idx<props->memoryTypeCount && (!(need.memoryTypeBits&(1u<<idx)) ||
            (props->memoryTypes[idx].propertyFlags&bits)!=bits))idx++;
    int ok=0;
    if(idx>=props->memoryTypeCount || need.size!=bytes) {
        log("manet-z17: incompatible memory types=%u size=%llu\n",idx,(unsigned long long)need.size);
        goto cleanup;
    }
    VkMemoryAllocateInfo alloc={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
        .allocationSize=need.size,.memoryTypeIndex=idx};
    rc=vkAllocateMemory(dev,&alloc,NULL,&mem);
    if(rc!=VK_SUCCESS || !mem){log("manet-z17: alloc=%d\n",rc);goto cleanup;}
    rc=vkBindBufferMemory(dev,b,mem,0);
    if(rc!=VK_SUCCESS){log("manet-z17: bind=%d\n",rc);goto cleanup;}
    void *map=NULL;
    rc=vkMapMemory(dev,mem,0,bytes,0,&map);
    if(rc!=VK_SUCCESS || !map){log("manet-z17: map=%d\n",rc);goto cleanup;}
    volatile uint32_t *p=map;
    for(unsigned i=0;i<bytes/4;i++)p[i]=0x175a0000u^i;
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    unsigned bad=0;
    uint32_t hash=2166136261u;
    for(unsigned i=0;i<bytes/4;i++){
        uint32_t v=p[i];
        bad+=v!=(0x175a0000u^i);
        hash=(hash^v)*16777619u;
    }
    vkUnmapMemory(dev,mem);
    log("manet-z17: buffer=%u type=%u bad=%u cpu_hash=%08x\n",bytes,idx,bad,hash);
    ok=!bad;
cleanup:
    vkDestroyBuffer(dev,b,NULL);
    if(mem)vkFreeMemory(dev,mem,NULL);
    return ok;
}

void z17_probe(Log log)
{
    const uint64_t begin=manet_zf1_now();
    log("manet-z17: start=%llu\n",(unsigned long long)begin);
    /* Keep this private ICD resident. Mesa owns dispatch callbacks beyond destroy. */
    void *lib=dlopen("/hakios/hakios/libmanetTurnip.dylib",RTLD_NOW|RTLD_LOCAL);
    if(!lib){const char *why=dlerror();log("manet-z17: dlopen failed %.210s\n",why?why:"unknown");return;}
    PFN_vkGetInstanceProcAddr get=(PFN_vkGetInstanceProcAddr)dlsym(lib,"vk_icdGetInstanceProcAddr");
    void (*stats)(uint32_t *)=(void (*)(uint32_t *))dlsym(lib,"manet_z17_stats");
    if(!get || !stats){log("manet-z17: missing exports\n");return;}
    PFN_vkCreateInstance create=(PFN_vkCreateInstance)get(NULL,"vkCreateInstance");
    if(!create){log("manet-z17: missing create\n");return;}
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="manet-z17",
                           .apiVersion=VK_API_VERSION_1_2};
    VkInstanceCreateInfo info={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst=VK_NULL_HANDLE;
    VkDevice dev=VK_NULL_HANDLE;
    VkResult rc=create(&info,NULL,&inst);
    log("manet-z17: loaded=1 instance=%d\n",rc);
    if(rc!=VK_SUCCESS || !inst)return;
    int ok=0;
    PFN_vkDestroyDevice destroy=NULL;
    PFN_vkDestroyInstance finish=(PFN_vkDestroyInstance)get(inst,"vkDestroyInstance");
    if(!finish){log("manet-z17: missing destroy_instance\n");return;}
#define FN(n) PFN_##n n=(PFN_##n)get(inst,#n);if(!n){log("manet-z17: missing " #n "\n");goto cleanup;}
    FN(vkEnumeratePhysicalDevices)
    FN(vkGetPhysicalDeviceProperties2)
    FN(vkGetPhysicalDeviceMemoryProperties)
    FN(vkGetPhysicalDeviceQueueFamilyProperties)
    FN(vkCreateDevice)
    FN(vkGetDeviceProcAddr)
#undef FN
    uint32_t count=0;
    rc=vkEnumeratePhysicalDevices(inst,&count,NULL);
    log("manet-z17: enumerate=%d count=%u\n",rc,count);
    if(rc!=VK_SUCCESS || count!=1)goto cleanup;
    VkPhysicalDevice phy=VK_NULL_HANDLE;
    rc=vkEnumeratePhysicalDevices(inst,&count,&phy);
    if(rc!=VK_SUCCESS || count!=1 || !phy)goto cleanup;
    VkPhysicalDeviceDriverProperties driver={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES};
    VkPhysicalDeviceProperties2 props={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&driver};
    vkGetPhysicalDeviceProperties2(phy,&props);
    const VkPhysicalDeviceProperties *hw=&props.properties;
    log("manet-z17: vendor=%x chip=%08x driver=%u api=%u name=%.80s\n",
        hw->vendorID,hw->deviceID,driver.driverID,hw->apiVersion,hw->deviceName);
    if(hw->vendorID!=0x5143 || hw->deviceID!=0x43051401 || driver.driverID!=VK_DRIVER_ID_MESA_TURNIP ||
       hw->apiVersion<VK_API_VERSION_1_2 || !strstr(hw->deviceName,"750"))goto cleanup;
    VkPhysicalDeviceMemoryProperties mem={0};
    vkGetPhysicalDeviceMemoryProperties(phy,&mem);
    if(!mem.memoryTypeCount || mem.memoryTypeCount>VK_MAX_MEMORY_TYPES)goto cleanup;
    uint32_t families=0;
    vkGetPhysicalDeviceQueueFamilyProperties(phy,&families,NULL);
    VkQueueFamilyProperties qp[8];
    if(!families || families>8)goto cleanup;
    vkGetPhysicalDeviceQueueFamilyProperties(phy,&families,qp);
    uint32_t q=0;
    while(q<families && (!(qp[q].queueFlags&VK_QUEUE_GRAPHICS_BIT) || !qp[q].queueCount))q++;
    if(q==families)goto cleanup;
    const float priority=1.0f;
    VkDeviceQueueCreateInfo queue={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex=q,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,
                           .pQueueCreateInfos=&queue};
    log("manet-z17: family=%u flags=%x types=%u creating=1\n",q,qp[q].queueFlags,mem.memoryTypeCount);
    rc=vkCreateDevice(phy,&ci,NULL,&dev);
    log("manet-z17: logical=%d\n",rc);
    if(rc!=VK_SUCCESS || !dev)goto cleanup;
    destroy=(PFN_vkDestroyDevice)vkGetDeviceProcAddr(dev,"vkDestroyDevice");
    PFN_vkGetDeviceQueue getq=(PFN_vkGetDeviceQueue)vkGetDeviceProcAddr(dev,"vkGetDeviceQueue");
    if(!destroy || !getq)goto cleanup;
    VkQueue handle=VK_NULL_HANDLE;
    getq(dev,q,0,&handle);
    log("manet-z17: graphics_queue=%d\n",!!handle);
    if(handle)ok=check_buffer(dev,vkGetDeviceProcAddr,&mem,log);
cleanup:
    if(destroy && dev)destroy(dev,NULL);
    finish(inst,NULL);
    uint32_t n[10]={0};
    stats(n);
    log("manet-z17: query=%u info=%u queues=%u alloc=%u cpu=%u stage=%u unmap=%u free=%u close=%u status=%u\n",
        n[0],n[1],n[2],n[3],n[4],n[5],n[6],n[7],n[8],n[9]);
    ok=ok && n[0]==2 && n[1]==2 && n[2]==1 && n[3] && n[3]==n[4] &&
        n[4]==n[5] && n[5]==n[6] && n[6]==n[7] && n[8]==1;
    log("manet-z17: finished=%d elapsed_us=%llu vk_submit=0\n",ok,
        (unsigned long long)(manet_zf1_now()-begin));
}
