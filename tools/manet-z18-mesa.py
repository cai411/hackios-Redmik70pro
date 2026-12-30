"""Apply a restricted vkCmdCopyBuffer lowering to the verified private z17 tree."""
from pathlib import Path
import subprocess as sp
import hashlib
TOOLS=Path(__file__).resolve().parent
PIN='4795507c4e120e6d27a8ccda17e8f64608575fcc'
TU=Path('src/freedreno/vulkan')
if Path.cwd() != Path.home()/'manet-build/z18':raise ValueError('z18 only')
def git(*args):
    return sp.check_output(['git','-C','mesa',*args])
def patch(name,changes):
    p=TU/name
    src=git('show',PIN+':'+str(p)).decode()
    new=src
    for a,b in changes:
        if new.count(a)!=1:raise ValueError((name,a,new.count(a)))
        new=new.replace(a,b)
    write(p,new,src)
def write(p,new,src):
    dest=Path('mesa')/p
    if dest.exists() and dest.read_text() not in [src,new]:raise ValueError(p)
    dest.write_text(new)
    git('add','-f',str(p))
    print(p,hashlib.sha256(new.encode()).hexdigest())
write(TU/'manet-z18-layout.h',(TOOLS/'manet-z18-layout.h').read_text(),None)
patch('manet-z17-kmd.h',[
    ('#include "NativeAdrenoABI.h"','#include "NativeAdrenoABI.h"\n#include "manet-z18-layout.h"'),
    ('2u << 20','Z18_APERTURE'),('256u << 10','Z18_MAX'),
    ('switch (method) {','''switch (method) {
   case Z18_OPEN: return !in && out==8;
   case Z18_COPY: return in==32 && out==8;''')])
patch('manet-z17-transport.inc',[
    ('if (kr == KERN_SUCCESS) {','if (kr == KERN_SUCCESS && method!=Z18_OPEN && method!=Z18_COPY) {'),
    ('if (dw_call(1,nullptr,0,&dw.params,sizeof(dw.params)) != KERN_SUCCESS ||','''uint64_t limits=0;
   if (dw_call(Z18_OPEN,nullptr,0,&limits,sizeof(limits)) != KERN_SUCCESS ||
       limits != ((uint64_t(Z18_APERTURE)<<32)|Z18_MAX) ||
       dw_call(1,nullptr,0,&dw.params,sizeof(dw.params)) != KERN_SUCCESS ||''')])
patch('tu_cmd_buffer.h',[
    ('struct tu_cmd_buffer\n{\n   struct vk_command_buffer vk;', '''void manet_z18_record_submit(void *submission, uint64_t src, uint64_t dst);
struct tu_cmd_buffer
{
   struct vk_command_buffer vk;
   struct {
      const uint32_t *cursor;
      unsigned entries, state;
      uint64_t src,dst;
   } z18;''')])
patch('tu_cmd_buffer.cc',[
    ('   return VK_SUCCESS;\n}\n\nstatic struct tu_cs\ntu_cmd_dynamic_state', '''   cmd_buffer->z18 = {};
   if (cmd_buffer->vk.level == VK_COMMAND_BUFFER_LEVEL_PRIMARY &&
       cmd_buffer->queue_family_index == TU_QUEUE_GENERAL) {
      cmd_buffer->z18.state = 1;
      cmd_buffer->z18.cursor = cmd_buffer->cs.cur;
      cmd_buffer->z18.entries = cmd_buffer->cs.entry_count;
   }
   return VK_SUCCESS;
}

static struct tu_cs
tu_cmd_dynamic_state'''),
    ('   /* We currently flush CCU at the end of the command buffer,','''   auto &z18=cmd_buffer->z18;
   z18.state = z18.state==2 && z18.cursor==cmd_buffer->cs.cur &&
               z18.entries==cmd_buffer->cs.entry_count ? 3 : 0;
   /* We currently flush CCU at the end of the command buffer,''')])
patch('tu_clear_blit.cc',[
    ('#include "tu_buffer.h"','#include "tu_buffer.h"\n#include "manet-z18-layout.h"'),
    ('   trace_start_copy_buffer(&cmd->trace, &cmd->cs, cmd);','''   // In addition to Turnip's normal recording, retain an exact description
   // for the board's one synchronous transfer. Never forward arbitrary IBs.
   auto &op18 = cmd->z18;
   const VkBufferCopy2 *r18 = pCopyBufferInfo->pRegions;
   bool eligible18 = op18.state==1 && op18.cursor==cmd->cs.cur &&
      op18.entries==cmd->cs.entry_count && pCopyBufferInfo->regionCount==1 &&
      r18->srcOffset==Z18_GUARD && r18->dstOffset==Z18_GUARD && r18->size==Z18_PAYLOAD &&
      src_buffer->bo && dst_buffer->bo && src_buffer->bo!=dst_buffer->bo &&
      src_buffer->vk.size==Z18_STORAGE && dst_buffer->vk.size==Z18_STORAGE &&
      vk_buffer_address(&src_buffer->vk,0)==src_buffer->bo->iova &&
      vk_buffer_address(&dst_buffer->vk,0)==dst_buffer->bo->iova;
   op18.state=0;
   trace_start_copy_buffer(&cmd->trace, &cmd->cs, cmd);'''),
    ('   trace_end_copy_buffer(&cmd->trace, &cmd->cs, total_size, unaligned_store);','''   trace_end_copy_buffer(&cmd->trace, &cmd->cs, total_size, unaligned_store);
   if (eligible18) {
      op18.src=src_buffer->bo->darwin_handle;
      op18.dst=dst_buffer->bo->darwin_handle;
      op18.cursor=cmd->cs.cur;
      op18.entries=cmd->cs.entry_count;
      op18.state=2;
   }''')])
patch('tu_queue.cc',[
    ('   result =\n      tu_queue_submit(queue, submit, vk_submit->waits, vk_submit->wait_count,\n                      vk_submit->signals, vk_submit->signal_count,\n                      u_trace_submission_data);','''   if (cmdbuf_count==1 && vk_submit->command_buffer_count==1 && !has_trace_points &&
       perf_pass_index==~0u && cmd_buffers[0]->z18.state==3)
      manet_z18_record_submit(submit,cmd_buffers[0]->z18.src,cmd_buffers[0]->z18.dst);
   result =
      tu_queue_submit(queue, submit, vk_submit->waits, vk_submit->wait_count,
                      vk_submit->signals, vk_submit->signal_count,
                      u_trace_submission_data);''')])
patch('tu_knl_darwin.cc',[
    ('/* Four BO slots, 256 KiB per allocation. */','/* Bounded z18 transfer heap. */'),
    ('device->heap.size = 4 * manet17::max_bo;', 'device->heap.size = manet17::span;'),
    ('struct tu_darwin_queue_submit {','struct tu_darwin_queue_submit {\n   uint64_t source18, dest18;'),
    ('static void *\ndarwin_submit_create(','''void manet_z18_record_submit(void *s, uint64_t src, uint64_t dst)
{
   auto *submit = (struct tu_darwin_queue_submit *)s;
   submit->source18=src;
   submit->dest18=dst;
}
static void *
darwin_submit_create('''),
    ('''   /* z16e only accepts the private fixed Metal draws. Never forward
    * a generic Vulkan IB or signal a fence for one. */
   if (util_dynarray_num_elements(&submit->commands,NativeAdrenoAbiSubmitBuffer))
      return VK_ERROR_FEATURE_NOT_PRESENT;''','''   // Synchronous backend. Only a completed kernel fence may signal the VkFence.
   if (util_dynarray_num_elements(&submit->commands,NativeAdrenoAbiSubmitBuffer)) {
      if (!submit->source18 || !submit->dest18 || submit->source18==submit->dest18 ||
          queue->msm_queue_id!=3 || wait_count || !signal_count)
         return VK_ERROR_FEATURE_NOT_PRESENT;
      uint64_t request[4]={queue->msm_queue_id,submit->source18,submit->dest18,Z18_PAYLOAD};
      uint64_t completed=0;
      if (dw_call(Z18_COPY,request,sizeof(request),&completed,sizeof(completed))!=KERN_SUCCESS ||
          completed!=7)
         return VK_ERROR_DEVICE_LOST;
      for (unsigned i=0;i<signal_count;i++) {
         struct vk_darwin_sync *s=container_of(signals[i].sync,struct vk_darwin_sync,vk);
         s->fence=0;
         p_atomic_set(&s->state,DARWIN_SYNC_SIGNALED);
      }
      if (dev->darwin_retire)
         ((struct darwin_retire_state *)dev->darwin_retire)->timeline_seq++;
      pthread_cond_broadcast(&dev->timeline_cond);
      return VK_SUCCESS;
   }
   if (submit->source18 || submit->dest18)return VK_ERROR_FEATURE_NOT_PRESENT;''')])
print('tree',git('write-tree').decode().strip())
