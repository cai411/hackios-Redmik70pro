#include "mini.h"

int main(int argc, char **argv, char **envp)
{
	char b[8];
	(void)argc; (void)argv; (void)envp;
	write(1, "init: hello\n", 12);
	b[0] = 65;
	write(1, b, 1);
	write(1, "\n", 1);
	write(1, "init: stack and write ok\n", 24);
	reboot(0x08);
	return 0;
}
