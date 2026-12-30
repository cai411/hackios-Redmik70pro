/* var52t: synchronous CPU model, no device doorbell or shared memory. */
static bool
manet_ring_move(volatile uint32_t *p, unsigned index, uint32_t *packet,
    unsigned words, bool send)
{
	if (index>1 || !packet || !words || words>255) return false;
	volatile uint32_t *q=p+6+12*index, *data=p+212+1024*index;
	unsigned r=q[10], w=q[11], stride=(words+3)&~3u;
	if (q[1]!=0x60020350u+4096*index || q[3]!=1024 ||
	    r>=1024 || w>=1024 || ((r|w)&3)) return false;
	if (send) {
		if (((packet[0]>>8)&255)!=words || stride>((r-w-1)&1023)) return false;
		for (unsigned j=0;j<stride;j++)
			data[(w+j)&1023]=j<words?packet[j]:0xfafafafau;
		q[11]=(w+stride)&1023;
	} else {
		if (stride>((w-r)&1023) || ((data[r]>>8)&255)!=words) return false;
		for (unsigned j=0;j<words;j++) packet[j]=data[(r+j)&1023];
		q[10]=(r+stride)&1023;
	}
	return true;
}

static bool
manet_ack_ok(const uint32_t *a, unsigned n, uint32_t request, bool query)
{
	return n==(query?4u:3u) && ((a[0]>>8)&4095)==(0x100u|n) &&
	    a[1]==request && a[n-1]==0;
}

static bool
manet_loop_test(volatile uint32_t *p)
{
	if (!manet_hfi_valid(p)) return false;
	volatile uint32_t *cmd=p+6, *msg=p+18;
	uint32_t request[]={0xfff0030cu,125,0}, copy[5]={0};
	cmd[10]=cmd[11]=1020;
	if (!manet_ring_move(p,0,request,3,true) || cmd[11] ||
	    p[212+1023]!=0xfafafafau || !manet_ring_move(p,0,copy,3,false) ||
	    cmd[10] || copy[0]!=request[0] || copy[1]!=125 || copy[2]) return false;
	uint32_t ack[]={0x1040cu,copy[0],42,0};
	if (!manet_ring_move(p,1,ack,4,true) || !manet_ring_move(p,1,copy,4,false) ||
	    !manet_ack_ok(copy,4,request[0],true) || copy[2]!=42 ||
	    manet_ack_ok(copy,4,request[0]^(1u<<20),true)) return false;
	copy[3]=1;
	if (manet_ack_ok(copy,4,request[0],true)) return false;
	uint32_t next[]={0x50fu,1,2,3,4};
	cmd[10]=cmd[11]=1020;
	if (!manet_ring_move(p,0,next,5,true) || cmd[11]!=4 || p[212]!=4 ||
	    manet_ring_move(p,0,copy,4,false) || cmd[10]!=1020 ||
	    !manet_ring_move(p,0,copy,5,false) || cmd[10]!=4) return false;
	for (unsigned i=0;i<5;i++) if (copy[i]!=next[i]) return false;
	uint32_t reply[]={0x1030fu,next[0],0};
	if (!manet_ring_move(p,1,reply,3,true) || !manet_ring_move(p,1,copy,3,false) ||
	    !manet_ack_ok(copy,3,next[0],false)) return false;
	/* Fill 1020 words, leaving one alignment unit to distinguish full from empty. */
	for (unsigned i=0;i<255;i++) if (!manet_ring_move(p,0,request,3,true)) return false;
	if (cmd[11] || manet_ring_move(p,0,request,3,true) || cmd[11] || p[212]!=4) return false;
	for (unsigned i=0;i<255;i++)
		if (!manet_ring_move(p,0,copy,3,false) || copy[0]!=request[0] ||
		    copy[1]!=125 || copy[2]) return false;
	if (cmd[10] || manet_ring_move(p,0,copy,3,false) || msg[10]!=8 || msg[11]!=8)
		return false;
	msg[10]=msg[11]=0;
	for (unsigned i=212;i<212+2048;i++) p[i]=0;
	return manet_hfi_valid(p);
}
