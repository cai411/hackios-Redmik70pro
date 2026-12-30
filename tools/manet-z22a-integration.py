"""Exercise staged CA calls through the real z22 mailbox and decode emitted packets.
The simulated A2D uses single-pass Q16 interpolation, the CA oracle uses two Q8 lerps.
"""
from pathlib import Path
import tempfile,subprocess,runpy,sys
tools=Path(__file__).resolve().parent
stage=tools.parent/'out/z22a-parts'
phase=sys.argv[1:]==['--phase']
if sys.argv[1:] and not phase:raise SystemExit('optional --phase')
p=tools/'manet-z22-host.py'
env=dict(__file__=str(p))
exec(p.read_text().split('with tempfile.TemporaryDirectory() as directory:')[0],env)
kernel=env['code'].split('static struct ca22_req make_req(')[0]
if phase:
    parts=runpy.run_path(str(tools/'manet-z22b-user.py'))['inputs']()
else:
    for name in ('manet-z22-abi.h','manet-z22-geometry.h','manet-z22a-stripe.h','manet-z22a-client.inc'):
        assert (stage/name).read_bytes()==(tools/name).read_bytes()
kernel+=r"""
int request(struct ca22_req *user) {
    reference=*user;
    struct ca22_req job=*user;
    const uint32_t *data=(void*)(uintptr_t)job.input;
    uint32_t *out=(void*)(uintptr_t)job.output;
    memcpy(src22,data,job.pitch*job.height*4);
    job.input=(uintptr_t)src22;job.output=(uintptr_t)out22;
    active=1;int rc=manet_ca22_submit(&job);active=0;
    assert(rc && !ca22_state);
    memcpy(out,out22,job.rows*CA22_PITCH*4);
    user->seq=job.seq;user->fence=job.fence;
    return 0;
}
extern void drive(void);
int main(void){
    assert(d30_map());d30_available=true;
    drive();
    assert(kicks>20 && kicks==ca22_done && ca22_submitted==kicks);
    manet_ca22_dump();
    d30_unmap();free((void*)memory);
    puts("PASS CA callback -> real copy and command construction -> emulated Q16 A2D -> Q8 reference");
}
"""
common=(tools/'manet-z22-client-test.c').read_text()
client=common[:common.index('static int fake_ioctl(int fd,unsigned long cmd,struct ca22_req *r){')]
client=client.replace('manet-z22-client.inc','manet-z22a-client.inc')
client+=r"""
extern int request(struct ca22_req *);
static int fake_ioctl(int fd,unsigned long cmd,struct ca22_req *r){
    assert(fd==7 && cmd==_IOWR('H',50,struct ca22_req));
    return request(r);
}
void drive(void){
    uint32_t seed=2108;
    for(unsigned i=0;i<CA22_PIXELS;i++)texture[i]=(seed=seed*1664525u+1013904223u);
    z22_init();unsigned rows=0,peak=0,confirmed=0;
    for(unsigned a=0;a<48;a++){
        unsigned n=a%3==0?588:828,step=a%3==0?65535:a%3==1?32768:16384;
        unsigned w=a%3==0?828:a%3==1?414:207;
        unsigned h=a%3==0?1772:a%3==1?896:448;
        setup(w,h,step);
        if(n==588)word(sd+52,7897088);
        now+=65000;
#ifdef CA22_TEST_PHASE
        unsigned base=(1+a/3)*2048;
#else
        unsigned base=step*(250+a*23)+step/2;
#endif
        for(unsigned j=0;j<199;j++){
            word(sd+60,base+step*j);
            memset(out,0x5a,sizeof(out));
            int hit=z22_project(1,reference,sd,n,out+1,0);
            if(!hit)continue;
            rows++;
            assert(out[0]==0x5a5a5a5a && out[n+1]==0x5a5a5a5a);
            reference(sd,n,expected,0);
            for(unsigned i=0;i<4*n;i++){
                int d=abs((int)((uint8_t *)expected)[i]-(int)((uint8_t *)(out+1))[i]);
                assert(d<=2);
                if((unsigned)d>peak)peak=d;
            }
            confirmed+=n;
        }
    }
    assert(!za_groups[1].bad && za_groups[1].first>8000 && rows==48*199);
    assert(za_groups[1].first_px+za_groups[1].audit_px==confirmed);
    assert(za_ok==48 && !za_failed);
    printf("validated rows=%u pixels=%u first=%u peak=%u\n",rows,confirmed,za_groups[1].first_px,peak);
    free(za_src);
}
"""
with tempfile.TemporaryDirectory() as folder:
    base=Path(folder)
    if phase:
        stage=base
        for name,blob in parts.items():
            if name.endswith(('.inc','.h')):(stage/name).write_bytes(blob)
        client='#define CA22_TEST_PHASE 1\n'+client.replace('manet-z22a-client.inc','manet-z22b-client.inc')
    (base/'client.c').write_text(client)
    (base/'kernel.c').write_text(kernel)
    subprocess.run(['gcc','-std=c11','-I',stage,'-D_XOPEN_SOURCE=700','-pthread','-O2','-ffp-contract=off','-no-pie',
      '-fsanitize=address,undefined','-fno-sanitize-recover=all','client.c','kernel.c','-o','integration'],cwd=base,check=True)
    subprocess.run([base/'integration'],check=True)
