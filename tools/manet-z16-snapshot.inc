/* snapshotK's exact comparison is still the CPU fallback. Do not first
 * copy the selected spans into saved: only retirements may install them. */
static unsigned z16_sample_x, z16_sample_y;
static unsigned snapshotK(uint8_t *saved,const uint8_t *src,unsigned stride,SpanK *bounds,bool reuse,unsigned frame,unsigned sid,unsigned request,unsigned *applied,unsigned *waitX)
{
    unsigned pixels=0, copied=0;
    struct z16_input *input=request?manet_z16_input(request):nullptr;
    // One presentation thread. The worker does not see coordinates or pointers.
    static unsigned span[Z16_N];
    unsigned n=0;
    if(input)memset(input->now,0,sizeof(input->now));
    for(unsigned y=0;y<1792;y++){
        uint8_t *dst=saved+y*3312;
        const uint8_t *line=src+(size_t)y*stride;
        unsigned l=0,h=18;
        if(reuse){
            if(equalK(line,dst,3312)){bounds[y]={1440,0};continue;}
            while(l<h && equalK(line+l*184,dst+l*184,184))l++;
            while(h>l && equalK(line+(h-1)*184,dst+(h-1)*184,184))h--;
        }
        bounds[y]={(uint16_t)((l?l-1:0)*80),(uint16_t)((h<18?h+1:18)*80)};
        if(input && n<Z16_N){
            for(;l<h && n<Z16_N;l++){
                if(reuse && equalK(line+l*184,dst+l*184,184))continue;
                unsigned at=z16_at(n);
                span[n++]=y*18+l;
                memcpy(input->now+at,line+l*184,184);
                if(reuse)memcpy(input->prior+at,dst+l*184,184);
                else memset(input->prior+at,0,184);
                if(n==Z16_N){
                    input->n=n;
                    manet_z16_publish(request);
                }
            }
        }
        if(l<h){
            memcpy(dst+l*184,line+l*184,(h-l)*184);
            copied+=h-l;
        }
    }
    if(input){
        if(!n){
            // No dirty spans. Refresh one real row segment, and report
            // zero source changes. This does not count as new desktop content.
            span[0]=0;n=1;
            memcpy(input->now,src,184);
            memcpy(input->prior,saved,184);
            bounds[0]={0,160};
        }
        if(n<Z16_N){
            input->n=n;
            manet_z16_publish(request);
        }
        uint64_t startX=mach_absolute_time();
        const uint32_t *patch=manet_v_take(request,frame,sid,nullptr);
        *waitX=(unsigned)micros(mach_absolute_time()-startX);
        bool use=patch!=nullptr;
        // Reject a surface that changed between capture and presentation.
        for(unsigned j=0;j<n && use;j++){
            const uint8_t *row=src+(size_t)(span[j]/18)*stride+(span[j]%18)*184;
            if(!equalK(row,(const uint8_t *)(patch+z16_at(j)),184))use=false;
        }
        for(unsigned j=0;j<n;j++){
            const uint8_t *row=src+(size_t)(span[j]/18)*stride+(span[j]%18)*184;
            const uint8_t *resolved=use?(const uint8_t *)(patch+z16_at(j)):row;
            memcpy(saved+span[j]*184,resolved,184);
        }
        if(use) {
            *applied=request;
            z16_sample_x=(span[0]%18)*80+40;
            z16_sample_y=((span[0]/18)*3200+1600)/1792;
        }
        unsigned counts[3]={};
        if(use)manet_z16_stats(request,counts);
        IOLog("manet-z16: put=%u f=%u sid=%u spans=%u cpu=%u first=%u use=%u reuse=%u delta=%u keep=%u clear=%u\n",
              request,frame,sid,n,copied,span[0],(unsigned)use,(unsigned)reuse,counts[0],counts[1],counts[2]);
    }
    /* Resolve both vertical neighbours using the original 8-bit sampling. */
