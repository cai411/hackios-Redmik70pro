/* Append complete original lines after the fixed head. The general ring
 * and linear panic tail keep their existing size and wrapping semantics.
 * Keep loader_keep_char on every input byte for touch and timing hints. */
static char z20_line[1024];
static unsigned z20_used;
static bool z20_continuation;
static unsigned z20_skipped;

static void z20_flush_line(void)
{
    for(unsigned i=0;i<z20_used;i++)z20_append(z20_line[i]);
    z20_used=0;
}

static bool z20_wanted(const char *s)
{
    if (!strncmp(s,"manet-",6) || !strncmp(s,"hakios26: manet-",16) ||
        !strncmp(s,"---",3) || !strncmp(s,"==",2))return true;
    static const char *const keys[]={
        "manet-","PANIC","panic","fatal","Fatal","watchdog","DeviceLost",
        "device lost","crash","assertion","Exception","GPU fault","gpu fault",
        "hang detected","IOMMU","SMMU","SError","undefined instruction"
    };
    for(unsigned i=0;i<sizeof(keys)/sizeof(keys[0]);i++)
        if(strstr(s,keys[i]))return true;
    return false;
}

static void loader_log_put_locked(char c)
{
    if(!loader_log_linear && !loader_keep_replaying)loader_keep_char(c);
    if(loader_log_linear || loader_keep_replaying || loader_log_len<LOADER_LOG_HEAD){
        z20_flush_line();
        z20_append(c);
        z20_continuation=c!='\n';
        return;
    }
    if(z20_continuation){
        z20_append(c);
        z20_continuation=c!='\n';
        return;
    }
    z20_line[z20_used++]=c;
    if(c=='\n'){
        z20_line[z20_used]=0;
        if(z20_wanted(z20_line))z20_flush_line();
        else {z20_used=0;z20_skipped++;}
    }else if(z20_used==sizeof(z20_line)-1){
        z20_flush_line();
        z20_continuation=true;
    }
}
