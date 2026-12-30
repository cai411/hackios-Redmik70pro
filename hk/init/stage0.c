#include <stddef.h>
#include "mini.h"

#ifndef STAGE0_RD
#define STAGE0_RD "/dev/md0"
#endif

int main(int argc, char **argv, char **envp)
{
	char buf[8];
	int fd, n;

	fd = open("/dev/console", 2 /*O_RDWR*/, 0);
	dup2(fd, 0); dup2(fd, 1); dup2(fd, 2);
	if (fd > 2) close(fd);

	printf("stage0: pid %d uid %d rd %s\n", getpid(), getuid(), STAGE0_RD);
	if (mount("apfs", "/hakios", 1 /*MNT_RDONLY*/, (void *)STAGE0_RD) != 0) {
		printf("stage0: mount failed errno %d\n", errno);
		goto out;
	}
	printf("stage0: mounted\n");

	fd = open("/hakios/sbin/init", 0, 0);
	printf("stage0: open init = %d errno %d\n", fd, errno);
	if (fd >= 0) {
		n = read(fd, buf, 4);
		printf("stage0: read init = %d b0 %x b1 %x errno %d\n", n, (unsigned)buf[0], (unsigned)buf[1], errno);
		close(fd);
	}

	buf[0] = 1; buf[1] = 2; buf[2] = 3; buf[3] = 4;
	printf("stage0: stack ok %d %d %d %d\n", (int)buf[0], (int)buf[1], (int)buf[2], (int)buf[3]);

	{
		/* argv[0] is how init learns it runs out of the image: with none it takes itself for the
		 * root of the boot and asks for /etc/rc instead of /hakios/etc/rc */
		static char *av[] = { "/hakios/sbin/init", NULL };

		execve("/hakios/sbin/init", av, NULL);
	}
	printf("stage0: execve(/hakios/sbin/init) errno %d\n", errno);
out:
	reboot(0x08);
	return 1;
}
