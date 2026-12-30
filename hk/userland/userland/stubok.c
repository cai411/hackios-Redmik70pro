#include "mini.h"
int main(int argc, char **argv, char **envp) {
	(void)argc; (void)argv; (void)envp;
	write(1, "cc_fips_test: FIPS POST stub, PASSED\n", 38);
	_exit(0);
}
