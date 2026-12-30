    // A swap with one opaque base and up to three ordered premultiplied
    // overlays can use a single A2D submission. Preserve the old path for
    // YUV, clipping, scan-directed and unsupported memory layouts.
    struct d30_reply answer30={};
    unsigned mode30=0, count30=0, mask30=0;
    if(!scanned && fGraphics && readyZ4 && phaseX>=2 && phaseX<=9 && gFilter &&
       fManetReadback && !fBackBuffer && !fDiff && !fFlipCount && !fScanTarget &&
       fPanelWidth==D30_X && fPanelHeight==D30_Y && fRowBytes==D30_X*4 &&
       fBase && surfaces[0] && fWidth && fHeight){
        struct d30_input stack30[SWAP_LAYERS]={};
        bool valid=true;
        for(unsigned i=0;i<SWAP_LAYERS;i++){
            MiniIOSurface *s=surfaces[i];
            uint32_t sid=swapWord(swap,SWAP_SURFACE(i));
            if(!s && !sid)continue;
            if(!s || !sid || sid!=s->sid || !s->kpixels || s->info.pixelFormat!=0x42475241 ||
               s->info.planeCount || s->info.bytesPerElement!=4 || s->info.bytesPerRow%4 ||
               s->info.bytesPerRow>65536 || s->info.width>16384 || s->info.height>16384){
                valid=false;break;
            }
            int32_t src[4],dst[4],x,y,r,b;
            memcpy(src,swap+SWAP_SOURCE(i),sizeof(src));memcpy(dst,swap+SWAP_DEST(i),sizeof(dst));
            if(src[2]<=0 || src[3]<=0){
                src[0]=src[1]=0;src[2]=s->info.width;src[3]=s->info.height;
            }
            if(dst[2]<=0 || dst[3]<=0){
                dst[0]=dst[1]=0;dst[2]=fWidth;dst[3]=fHeight;
            }
            if(src[0]<0 || src[1]<0 || src[2]<=0 || src[3]<=0 ||
               src[2]>D30_W || src[3]>D30_H ||
               (uint64_t)src[0]+src[2]>s->info.width || (uint64_t)src[1]+src[3]>s->info.height ||
               dst[0]<0 || dst[1]<0 || (uint64_t)dst[0]+dst[2]>fWidth ||
               (uint64_t)dst[1]+dst[3]>fHeight || (uint64_t)(src[0]+src[2])*4>s->info.bytesPerRow ||
               !s->holds((uint64_t)(src[1]+src[3]-1)*s->info.bytesPerRow,(uint64_t)(src[0]+src[2])*4) ||
               !panelSpan(dst[0],dst[2],fWidth,fPanelWidth,&x,&r) ||
               !panelSpan(dst[1],dst[3],fHeight,fPanelHeight,&y,&b) ||
               x<0 || y<0 || r<=x || b<=y || r>D30_X || b>D30_Y){
                valid=false;break;
            }
            struct d30_input &l=stack30[count30++];
            l.rect={(unsigned)src[2],(unsigned)src[3],(unsigned)x,(unsigned)y,(unsigned)r,(unsigned)b};
            l.stride=(unsigned)s->info.bytesPerRow;l.sid=sid;
            OSIncrementAtomic((volatile SInt32 *)&s->shownReading);
            mask30|=1u<<i;
            const uint8_t *px=s->pixels();
            if(!px){valid=false;break;}
            l.pixels=px+(size_t)src[1]*l.stride+4*src[0];
        }
        if(valid && count30){
            uint64_t start=mach_absolute_time();
            mode30=manet_d30(stack30,count30,fSwapsShown+1,beginL,submittedK,
                             (volatile uint64_t *)fBase,&answer30);
            if(mode30){
                base28=mach_absolute_time()-start;scaled28=1;blend28=count30-1;
                recorded=surfaces[0];layers=mask30;fOver=true;
                pixelsK=answer30.pixels;compareK=answer30.stage;
                surfaceV=stack30[0].sid;
                __atomic_add_fetch(&manet_frames37,1u,__ATOMIC_RELAXED);
            }else if(answer30.failed)priorK=false;
        }
        for(unsigned i=0;i<SWAP_LAYERS;i++)if(mask30&(1u<<i))
            OSDecrementAtomic((volatile SInt32 *)&surfaces[i]->shownReading);
    }
