"""Exercise the generated async client using observed X, synthetic Y and pitches."""
from pathlib import Path
import subprocess,sys,tempfile,runpy
tools=Path(__file__).resolve().parent
fixture=tools/'manet-z22b-test.py'
env={'__file__':str(fixture)}
exec(fixture.read_text().split('client=common+code')[0],env)
parts=runpy.run_path(str(tools/'manet-z22c-user.py'))['inputs']()
common=env['common'].replace('manet-z22b-client.inc','manet-z22c-client.inc')
client=common+env['code']+r"""
static void complete(void){
    assert(queued && za_state==1);
    void (*work)(void*)=queued;
    queued=0;
    work(NULL);
    assert(zq_ready && za_state==1);
}
static void prepare(int x,int dx){
    setup(373,807,dx);word(sd+52,x);word(sd+84,984531774);
    word(sd+92,1065241368);word(info+16,1504);
    now+=50000;
}
int main(void){
    setbuf(stdout,0);
    uint32_t seed=179;
    for(unsigned i=0;i<CA22_PIXELS;i++)texture[i]=(seed=seed*1664525u+1013904223u);
    z22_init();assert(za_src && za_out);
    const int cases[][4]={{-440096,30433,-972986,30520},{-591014,30798,-1300763,30887},
                      {-384092,30298,-851351,30298},{-584022,30781,-1285577,30693},
                      {-1198290,32267,9774226,32360}};
    for(unsigned a=0;a<5;a++){
        const int *p=cases[a];
        prepare(p[0],p[1]);unsigned wins=0,stale=za_groups[1].stale;
        int changed=0;
        for(int j=0;j<1360;j++){
            int y=p[2]+j*p[3];
            if(j==320)complete();
            if(j==8 || j==9 || j==13)continue;
            if(j==560){ /* Change a real tap after the GPU has finished. */
                for(unsigned r=0;r<807;r++)texture[376*r+120]^=1;
                changed=1;
            }
            if(j==590){
                for(unsigned r=0;r<807;r++)texture[376*r+120]^=1;
                changed=0;
            }
            int used=run(1,828,y);
            if(changed || j<320)assert(!used);
            if(used){
                wins++;
                unsigned edge=zbp_count;
                assert(edge>0 && edge<128);
                assert(!memcmp(out+829-edge,expected+828-edge,4*edge));
            }
        }
        printf("case %u dx=%d dy=%d wins=%u stale=%u peak=%u\n",a,p[1],p[3],wins,
              za_groups[1].stale-stale,za_groups[1].peak);
        assert(za_sent==a+1 && za_ok==a+1 && wins>310 && za_groups[1].stale>stale);
        assert(!za_groups[1].bad && !queued);
    }
    assert(!za_groups[1].reuse && za_groups[1].first>2000);
    unsigned first=za_groups[1].first;
    z22_dump();
    /* No interleaving request can change a pending snapshot. */
    prepare(-440096,30433);
    for(int j=0;j<20;j++)assert(!run(1,828,-972986+j*30520));
    assert(queued && za_sent==6);
    prepare(-591014,30798);
    for(int j=0;j<100;j++)assert(!run(1,828,-1300763+j*30887));
    assert(za_sent==6);
    fault=2;complete();
    assert(!run(1,828,32768) && za_failed==1);
    prepare(-384092,30298);
    for(int j=0;j<20;j++)assert(!run(1,828,-851351+j*30298));
    assert(za_sent==7 && queued);
    zf_deadline=1;fault=0;unsigned before=seq;complete();
    for(int j=0;j<80;j++)assert(!run(2,828,32768+j*30298));
    assert(za_failed==2 && za_sent==7 && seq==before && !queued);
    printf("PASS async client first=%u; missed rows, changed taps, late work, fence and closure\n",first);
    free(za_src);
}
"""
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        base=Path(folder)
        for name,body in parts.items():
            if name.endswith(('.inc','.h')):(base/name).write_bytes(body)
        src=base/'client.c'
        src.write_text(client)
        exe=base/'test.exe'
        cc=['clang'] if sys.platform=='win32' else ['gcc','-no-pie',
                  '-fsanitize=address,undefined','-fno-sanitize-recover=all']
        subprocess.run(cc+['-std=c11','-I',base,'-O2','-ffp-contract=off',src,'-o',exe],check=True)
        subprocess.run([exe],check=True)
