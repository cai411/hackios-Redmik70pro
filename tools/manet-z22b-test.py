"""Use the z22 software texture device on the exact generated z22b client."""
from pathlib import Path
import tempfile,runpy,subprocess,sys
tools=Path(__file__).resolve().parent
parts=runpy.run_path(str(tools/'manet-z22b-user.py'))['inputs']()
common=(tools/'manet-z22-client-test.c').read_text().split('static void complete(')[0]
common=common.replace('manet-z22-client.inc','manet-z22b-client.inc').replace('z22_dst','za_out').replace('z22_src','za_src')
common=common.replace('int y=(int)(z22_word(p+60)>>8)-128;', 'int y=((int)(float)(int)z22_word(p+60)>>8)-128;')
common=common.replace('int x=(int)((z22_word(p+52)+i*z22_word(p+56))>>8)-128;', '''
        int raw=(int)(z22_word(p+52)+i*z22_word(p+56));
        float f=(float)raw, left,right;
        memcpy(&left,p+84,4);memcpy(&right,p+92,4);
        left*=w*65536-1;right*=w*65536-1;
        if(f<left)f=left;
        if(f>right)f=right;
        int x=((int)f>>8)-128;''')
src=(tools/'manet-z22a-test.py').read_text()
if sys.platform=='win32':
    common=common.replace('#include <sys/ioctl.h>','#define _IOWR(a,b,c) 50')
common=common.replace('pixel(texture,w,w,h,x,y,0)','pixel(texture,z22_word(info+16)/4,w,h,x,y,0)')
code=src.split('code=common+r"""',1)[1].split('"""',1)[0].split('int main(void)')[0]
code=code.replace('assert(abs((int)((uint8_t *)expected)[i]-(int)((uint8_t *)(out+1))[i])<=2);',
    r'''if(abs((int)((uint8_t *)expected)[i]-(int)((uint8_t *)(out+1))[i])>2){
        fprintf(stderr,"mismatch dx=%u y=%d byte=%u ref=%u actual=%u top=%d y0=%u y1=%u\n",
             z22_word(sd+56),y,i,((uint8_t*)expected)[i],((uint8_t*)(out+1))[i],
             za_live.top,za_live.io.y0,za_live.io.y1);
        abort();
    }''')
client=common+code+r"""
int main(void){
    setbuf(stdout,NULL);
    uint32_t s=1873;
    for(unsigned i=0;i<CA22_PIXELS;i++)texture[i]=(s=s*1664525u+1013904223u);
    z22_init();
    unsigned cases=0,hits=0,total=0;
    for(unsigned a=0;a<4;a++){
        unsigned dx=(unsigned[]){65535,65536,32768,16384}[a];
        unsigned w=(dx*828+65535)>>16;
        for(unsigned i=1;i<=16;i++){
            now+=60000;
            setup(w,1792,dx);
            word(sd+52,dx==65535?32768:dx/2);
            int y0=i*2048;
            unsigned fit=0;
            /* Invalidate the previous stripe, as on a newly drawn frame. */
            for(unsigned j=0;j<256;j++)texture[j*w]^=0x53646131;
            for(unsigned j=0;j<200;j++){
                int used=run(1,828,y0+j*dx);
                assert(za_state!=3);
                fit+=used;
            }
            assert(fit>=180);
            cases++;hits+=fit;total+=200;
        }
    }
    assert(cases==za_sent && za_sent==za_ok && !za_failed);
    printf("PASS %u synthetic textures %u/%u rows exact source comparison, peak=%u\n",
            cases,hits,total,za_groups[1].peak);
    assert(za_groups[1].peak<=2 && !za_groups[1].bad);
    /* Recorded g1 coordinates, synthetic texels. The final span is g2
     * replayed with the decision window open for geometry testing only. */
    const int pts[][4]={{-384092,30298,-851351,13},{-584022,30781,-1285577,20},
                        {-1198290,32267,8835783,38}};
    for(unsigned a=0;a<3;a++){
        now+=60000;
        const int *pt=pts[a];
        setup(373,807,pt[1]);
        word(sd+52,pt[0]);word(sd+84,984531774);word(sd+92,1065241368);
        word(info+16,1504);
        unsigned before=zbp_cpu[1],used=0,audits=za_groups[1].audit;
        for(int j=0;j<220;j++){
            if(!run(1,828,pt[2]+j*pt[1]))continue;
            used++;
            assert(!memcmp(out+1+828-pt[3],expected+828-pt[3],4*pt[3]));
        }
        assert(za_state==2 && zbp_count==(unsigned)pt[3]);
        assert(zbp_cpu[1]-before==(used-(za_groups[1].audit-audits))*zbp_count);
        printf("recorded geometry %u used=%u/220 cpu tail=%u peak=%u\n",
            a,used,zbp_count,za_groups[1].peak);
        assert(used>=36 && !za_groups[1].bad);
        /* A much earlier clamp must still fail closed, even with a
         * matching pitch and source and the same column increments. */
        now+=60000;
        word(sd+92,0x3f000000);
        unsigned submitted=za_sent;
        assert(!run(1,828,pt[2]) && submitted==za_sent);
        word(sd+92,1065241368);
        assert(!run(2,828,700*65536) && submitted==za_sent);
    }
    setup(828,1792,65536);
    now+=60000;fault=1;assert(!run(1,828,1720*65536));
    now+=60000;fault=2;assert(!run(1,828,1720*65536));
    assert(za_failed==2 && za_state==0);
    za_failed=0;now+=60000;fault=3;
    assert(run(1,828,1720*65536) && za_state==3 && za_groups[1].bad==1);
    assert(!run(1,828,1721*65536));
    free(za_src);
}
"""
with tempfile.TemporaryDirectory() as folder:
    base=Path(folder)
    for name,body in parts.items():
        if name.endswith(('.inc','.h')):(base/name).write_bytes(body)
    (base/'client.c').write_text(client)
    for source in [tools/'manet-z22b-phase-test.c',base/'client.c']:
        exe=base/'test.exe'
        cc=['clang'] if sys.platform=='win32' else ['gcc','-no-pie',
                  '-fsanitize=address,undefined','-fno-sanitize-recover=all']
        subprocess.run(cc+['-std=c11','-I',base,'-O2','-ffp-contract=off',source,'-o',exe],check=True)
        subprocess.run([exe],check=True)
