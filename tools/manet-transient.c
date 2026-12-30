/* Use the host reader's image callbacks and compare both modes on one volume. */
#define main apfs_tool_main
#include "apfs-tool.c"
#undef main
#include <assert.h>

static bool transient;
bool manet_apfs_transient_enabled(void) { return transient; }

int main(int argc, char **argv)
{
    struct apfs_nx nx;
    struct apfs_vol vol;
    struct apfs_inode ino;
    struct apfs_cfile cf[2] = {0};
    uint64_t id, size;
    uint8_t dt;
    static uint8_t buf[2][1024 * 1024];
    assert(argc == 5 && !open_image(argv[1], &nx, &vol));
    assert(!apfs_path_lookup(&vol, argv[2], &id, &dt));
    assert(!apfs_inode_get(&vol, id, &ino));
    assert(!apfs_inode_size(&vol, &ino, &size) && size);
    ino.size = size;
    uint64_t offsets[] = {strtoull(argv[3], NULL, 0), 0, 16384, 65535, 3, size - 1, 0, 0};
    size_t lengths[] = {strtoul(argv[4], NULL, 0), 16384, 32768, 32768, 131072, 4096, 65536, 16384};
    assert(offsets[0] < size);
    for (unsigned j = 0; j < sizeof(offsets)/sizeof(*offsets); ++j) {
        if (offsets[j] >= size) continue;
        size_t expected = lengths[j] < size - offsets[j] ? lengths[j] : size - offsets[j];
        assert(lengths[j] <= sizeof(buf[0]));
        for (int k = 0; k < 2; ++k) {
            size_t got = 0;
            transient = k;
            memset(buf[k], k, sizeof(buf[k]));
            assert(!apfs_read_file(&vol, &ino, &cf[k], offsets[j], buf[k], lengths[j], &got));
            assert(got == expected && cf[k].type == 4);
            assert(k ? (!cf[k].held_data && !cf[k].held_cap && cf[k].held == APFS_NO_PIECE)
                     : (cf[k].held_data && cf[k].held_cap == 65536));
        }
        assert(!memcmp(buf[0], buf[1], expected));
    }
    apfs_cfile_fini(&cf[0]);
    apfs_cfile_fini(&cf[1]);
    apfs_nx_close(&nx);
    puts(argv[2]);
    return 0;
}
