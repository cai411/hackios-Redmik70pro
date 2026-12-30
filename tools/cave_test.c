void f(unsigned long a){ __asm__ volatile("mov x16,#4\n\tsvc #0x80" : : "r"(a) : "x16"); }
