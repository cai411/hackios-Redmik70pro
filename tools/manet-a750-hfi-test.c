#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include "manet-a750-hfi.h"
#ifdef MANET_LOOP_TEST
#include "manet-a750-loop.h"
#endif

int main(void)
{
	static uint32_t buf[18*1024+1];
	const unsigned va=0x60020000;
	buf[18*1024]=0xdeadbeef;
	assert(!manet_hfi_prepare(NULL,va,18));
	assert(!manet_hfi_prepare(buf,va+4096,18));
	assert(!manet_hfi_prepare(buf,va,17));
	buf[211]=1;
	assert(!manet_hfi_prepare(buf,va,18) && !buf[1]);
	buf[211]=0;
	assert(manet_hfi_prepare(buf,va,18));
#ifdef MANET_LOOP_TEST
	assert(manet_loop_test(buf));
	uint32_t a[255]={0}, b[255]={0};
	for (unsigned j=1;j<255;j++) a[j]=0x12340000+j;
	for (unsigned n=1;n<=255;n++) {
		a[0]=(n<<8)|12;
		for (unsigned start=0;start<1024;start+=4) {
			buf[16]=buf[17]=start;
			assert(manet_ring_move(buf,0,a,n,true));
			assert(buf[17]==((start+((n+3)&~3u))&1023));
			assert(manet_ring_move(buf,0,b,n,false));
			assert(buf[16]==buf[17]);
			for (unsigned k=0;k<n;k++) assert(a[k]==b[k]);
		}
	}
	buf[16]=buf[17]=0;
	assert(!manet_ring_move(buf,0,a,256,true));
	assert(!manet_ring_move(buf,0,a,0,true));
	buf[17]=1024;
	assert(!manet_ring_move(buf,0,a,255,true));
	buf[17]=4;
	buf[212]=0xff0c;
	assert(!manet_ring_move(buf,0,b,255,false) && !buf[16]);
	buf[17]=0;
	for (unsigned j=212;j<212+1024;j++) buf[j]=0;
	assert(manet_hfi_valid(buf));
	fprintf(stderr,"65280 length/offset combinations passed\n");
#endif
	assert(!manet_hfi_prepare(buf,va,18));
	assert(buf[18*1024]==0xdeadbeef);
	for (unsigned i=0;i<18*1024;i++) {
		buf[i]^=1;
		assert(!manet_hfi_valid(buf));
		buf[i]^=1;
	}
	assert(manet_hfi_valid(buf));
	return fwrite(buf,4,18*1024,stdout)==18*1024 ? 0 : 1;
}
