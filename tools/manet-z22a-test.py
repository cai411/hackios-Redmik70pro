"""Exercise the actual bounded CA callback under ASan/UBSan with synthetic content."""
import subprocess,tempfile
from pathlib import Path
tools=Path(__file__).resolve().parent
common=(tools/'manet-z22-client-test.c').read_text().split('static void complete(')[0]
common=common.replace('manet-z22-client.inc','manet-z22a-client.inc').replace('z22_dst','za_out').replace('z22_src','za_src')
code=common+r"""
static int run(unsigned group,unsigned n,int y){
    word(sd+60,(unsigned)y);
    memset(out,0x5a,sizeof(out));
    int used=z22_project(group,reference,sd,n,out+1,0);
    assert(out[0]==0x5a5a5a5a);
    for(unsigned i=n+1;i<830;i++)assert(out[i]==0x5a5a5a5a);
    if(used){
        reference(sd,n,expected,0);
        for(unsigned i=0;i<n*4;i++)
            assert(abs((int)((uint8_t *)expected)[i]-(int)((uint8_t *)(out+1))[i])<=2);
    }else for(unsigned i=1;i<=n;i++)assert(out[i]==0x5a5a5a5a);
    return used;
}
int main(void){
    unsigned s=1234;
    for(unsigned i=0;i<CA22_PIXELS;i++)texture[i]=(s=s*1664525u+1013904223u);
    z22_init();assert(za_src && za_out);
    setup(828,1772,65535);word(sd+52,7897088);
    for(unsigned j=100;j<300;j++)assert(run(0,588,j*65536+32768));
    assert(za_groups[0].first>180 && !za_groups[0].bad);
    assert(run(0,588,123*65536+32768) && za_groups[0].reuse==1);
    texture[123*828+180]^=2;
    assert(!run(0,588,123*65536+32768));
    texture[123*828+180]^=2;
    assert(za_groups[0].stale==1);
    assert(!run(0,588,1400*65536+32768));
    for(unsigned mul=1;mul<=4;mul*=2){
        unsigned step=65536/mul;
        setup(828/mul,1792/mul,step);now+=60000;
        for(unsigned i=0;i<240;i++)assert(run(1,828,i*step+step/2));
        assert(!za_groups[1].bad);
        word(sd+64,1);assert(!run(1,828,32768));word(sd+64,0);
        word(delta+12,0x3e800000);assert(!run(1,828,32768));word(delta+12,0);
        word(sd+56,0xffffffff);assert(!run(1,828,32768));
    }
    assert(za_groups[1].copy>220 && za_groups[1].first>450);
    setup(828,1792,65535);word(sd+52,32768);
    now+=60000;
    assert(run(1,828,31568)); /* clamped first row has no visible phase */
    assert(!run(1,828,65536+31568)); /* fractional Y mismatch must fall back */
    for(unsigned i=0;i<3;i++){
        now+=60000;
        for(unsigned j=1;j<=180;j++)assert(run(1,828,(i*420+j)*65536+31568));
        assert(!za_groups[1].bad);
    }
    now+=60000;setup(828,1792,65536);word(sd+52,32768+6000);
    for(unsigned j=1;j<=120;j++)assert(run(1,828,j*65536+6000));
    word(sd+92,0x3f000000);now+=60000;
    assert(!run(1,828,65536));assert(za_groups[1].reason[4]);
    word(sd+92,0x3f800000);
    assert(!run(2,828,1720*65536));
    now+=60000;fault=1;assert(!run(1,828,1720*65536));
    now+=60000;fault=2;assert(!run(1,828,1720*65536));
    assert(za_failed==2 && za_state==0);
    za_failed=0;now+=60000;fault=3;
    assert(run(1,828,1720*65536) && za_state==3 && za_groups[1].bad==1);
    assert(!run(1,828,1721*65536));
    z22_dump();free(za_src);
    puts("PASS actual z22 crop, 828 spans, fractional translation, scaling, closure, mutable input, bad ioctl, wrong fence, pixel mismatch and guards");
}
"""
with tempfile.TemporaryDirectory() as folder:
    exe=Path(folder)/'stripe'
    subprocess.run(['gcc','-std=c11','-I',tools,'-O2','-ffp-contract=off','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c','-o',exe,'-'],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
