        .section __TEXT,__text
        .set POOL, 0x1edd59000
        .set STUB, 0x1bffc8000
t1:     adrp x11, POOL
        add  x11, x11, #0x850
t2:     adrp x9, STUB
        add  x9, x9, #0
