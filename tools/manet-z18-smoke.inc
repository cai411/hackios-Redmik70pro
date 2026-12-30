#include "manet-z18-layout.h"
static int check_transfer(VkDevice dev,VkQueue queue,uint32_t family,PFN_vkGetDeviceProcAddr get,
                          const VkPhysicalDeviceMemoryProperties *mem,Log log)
{
#define LOAD(n) PFN_##n n=(PFN_##n)get(dev,#n); if(!n){log("manet-z18: missing " #n "\n");return 0;}
    LOAD(vkCreateBuffer)
    LOAD(vkGetBufferMemoryRequirements)
    LOAD(vkAllocateMemory)
    LOAD(vkBindBufferMemory)
    LOAD(vkMapMemory)
    LOAD(vkUnmapMemory)
    LOAD(vkDestroyBuffer)
    LOAD(vkFreeMemory)
    LOAD(vkCreateCommandPool)
    LOAD(vkDestroyCommandPool)
    LOAD(vkAllocateCommandBuffers)
    LOAD(vkBeginCommandBuffer)
    LOAD(vkEndCommandBuffer)
    LOAD(vkCmdCopyBuffer)
    LOAD(vkCreateFence)
    LOAD(vkGetFenceStatus)
    LOAD(vkWaitForFences)
    LOAD(vkDestroyFence)
    LOAD(vkQueueSubmit)
#undef LOAD
    int ok=0;
    VkBuffer buf[2]={0};
    VkDeviceMemory storage[2]={0};
    void *maps[2]={0};
    VkFence fence=VK_NULL_HANDLE;
    VkCommandPool pool=VK_NULL_HANDLE;
    VkCommandBuffer cb=VK_NULL_HANDLE;
    VkResult rc;
    const uint64_t start=manet_zf1_now();
    log("manet-z18: transfer begin=%llu storage=%u payload=%u\n",(unsigned long long)start,Z18_STORAGE,Z18_PAYLOAD);
#define CALL(n,...) do{rc=n(__VA_ARGS__); if(rc!=VK_SUCCESS){log("manet-z18: failed " #n " rc=%d\n",rc);goto out;}}while(0)
    for(unsigned i=0;i<2;i++){
        VkBufferCreateInfo d={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=Z18_STORAGE,
            .usage=i?VK_BUFFER_USAGE_TRANSFER_DST_BIT:VK_BUFFER_USAGE_TRANSFER_SRC_BIT,
            .sharingMode=VK_SHARING_MODE_EXCLUSIVE};
        CALL(vkCreateBuffer,dev,&d,NULL,&buf[i]);
        VkMemoryRequirements req={0};
        vkGetBufferMemoryRequirements(dev,buf[i],&req);
        const uint32_t bits=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
        uint32_t type=0;
        while(type<mem->memoryTypeCount && (!(req.memoryTypeBits&(1u<<type)) ||
            (mem->memoryTypes[type].propertyFlags&bits)!=bits))type++;
        if(type==mem->memoryTypeCount || req.size!=Z18_STORAGE){
            log("manet-z18: incompatible type=%u need=%llu\n",type,(unsigned long long)req.size);
            goto out;
        }
        VkMemoryAllocateInfo alloc={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
            .allocationSize=req.size,.memoryTypeIndex=type};
        CALL(vkAllocateMemory,dev,&alloc,NULL,&storage[i]);
        CALL(vkBindBufferMemory,dev,buf[i],storage[i],0);
        CALL(vkMapMemory,dev,storage[i],0,Z18_STORAGE,0,&maps[i]);
        volatile uint32_t *ptr=maps[i];
        for(unsigned k=0;k<Z18_STORAGE/4;k++){
            unsigned j=k-Z18_GUARD/4;
            ptr[k]=j<Z18_PAYLOAD/4?(i?~z18_pixel(j):z18_pixel(j)):z18_sentinel(k,i);
        }
    }
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    VkCommandPoolCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    CALL(vkCreateCommandPool,dev,&pci,NULL,&pool);
    VkCommandBufferAllocateInfo cai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
        .commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    CALL(vkAllocateCommandBuffers,dev,&cai,&cb);
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
        .flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    CALL(vkBeginCommandBuffer,cb,&begin);
    VkBufferCopy copy={Z18_GUARD,Z18_GUARD,Z18_PAYLOAD};
    vkCmdCopyBuffer(cb,buf[0],buf[1],1,&copy);
    CALL(vkEndCommandBuffer,cb);
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    CALL(vkCreateFence,dev,&fi,NULL,&fence);
    VkResult before=vkGetFenceStatus(dev,fence);
    log("manet-z18: recorded=1 fence_before=%d\n",before);
    if(before!=VK_NOT_READY)goto out;
    VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
    uint64_t submit=manet_zf1_now();
    CALL(vkQueueSubmit,queue,1,&si,fence);
    CALL(vkWaitForFences,dev,1,&fence,VK_TRUE,20000000000ULL);
    CALL(vkGetFenceStatus,dev,fence);
    uint64_t retired=manet_zf1_now();
    log("manet-z18: submit=0 wait=0 fence_after=0 elapsed_us=%llu\n",(unsigned long long)(retired-submit));
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    unsigned bad=0,guard=0;
    uint32_t hash=2166136261u;
    for(unsigned k=0;k<Z18_STORAGE/4;k++){
        unsigned j=k-Z18_GUARD/4;
        uint32_t a=((volatile uint32_t *)maps[0])[k],b=((volatile uint32_t *)maps[1])[k];
        if(j<Z18_PAYLOAD/4){
            bad+=a!=z18_pixel(j) || b!=a;
            hash=(hash^b)*16777619u;
        }else guard+=a!=z18_sentinel(k,0) || b!=z18_sentinel(k,1);
    }
    log("manet-z18: readback=%u bad=%u guard=%u hash=%08x\n",Z18_PAYLOAD/4,bad,guard,hash);
    ok=!bad && !guard;
out:
    if(fence)vkDestroyFence(dev,fence,NULL);
    if(pool)vkDestroyCommandPool(dev,pool,NULL);
    for(unsigned i=0;i<2;i++){
        if(maps[i])vkUnmapMemory(dev,storage[i]);
        if(buf[i])vkDestroyBuffer(dev,buf[i],NULL);
        if(storage[i])vkFreeMemory(dev,storage[i],NULL);
    }
    return ok;
#undef CALL
}
