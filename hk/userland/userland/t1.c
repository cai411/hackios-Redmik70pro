/* t1: the smallest static program that tells us what the image really looks like.
 *
 * It is run from /etc/rc, so its parent (init) hands it the same environment
 * dyld would get, DYLD_SHARED_CACHE_DIR included.  What it prints answers the
 * three questions a failing dyld leaves open:
 *
 *   - did the variable survive fork/exec?
 *   - does the directory it names exist, and can it be opened (the links
 *     /System/Library/Caches/com.apple.dyld and /System/Cryptexes/OS point into
 *     /private/preboot)?
 *   - does the cache file under it open, and what are its first eight bytes
 *     ("dyld_v1  arm64e" is the only magic this dyld takes for a plain cache)
 *
 * usage: t1                    the paths above
 *        t1 PATH [PATH ...]    those instead
 */

#include "mini.h"

static void
show(const char *what, const char *path)
{
	int fd = open(path, O_RDONLY, 0);
	unsigned char head[16];
	long n;
	int err = errno;

	if (fd < 0) {
		printf("t1: %-10s open %s = -1 (errno %d)\n", what, path, err);
		return;
	}
	n = read(fd, head, sizeof(head));
	err = errno;
	printf("t1: %-10s open %s = %d, read %ld (errno %d): ", what, path, fd, n, err);
	if (n > 0) {
		for (long i = 0; i < n && i < 8; i++) {
			printf("%02x ", head[i]);
		}
		printf(" | ");
		for (long i = 0; i < n && i < 8; i++) {
			int c = head[i];
			printf("%c", (c >= 32 && c < 127) ? c : '.');
		}
	}
	printf("\n");

	/* can this file be mapped here at all?  dyld's cache is mapped, not read,
	 * so a read that works says nothing about it */
	{
		struct stat st;

		if (fstat(fd, &st) == 0 && st.st_size > 0) {
			void *m = mmap(NULL, (size_t)st.st_size, PROT_READ, MAP_PRIVATE, fd, 0);

			if (m == MAP_FAILED) {
				printf("t1: %-10s mmap private %lu = FAILED (errno %d)\n",
				    what, (unsigned long)st.st_size, errno);
			} else {
				printf("t1: %-10s mmap private %lu = %lx (first %02x %02x)\n",
				    what, (unsigned long)st.st_size, (unsigned long)m,
				    ((unsigned char *)m)[0], ((unsigned char *)m)[1]);
				munmap(m, (size_t)st.st_size);
			}
			m = mmap(NULL, (size_t)st.st_size, PROT_READ, MAP_SHARED, fd, 0);
			if (m == MAP_FAILED) {
				printf("t1: %-10s mmap shared %lu = FAILED (errno %d)\n",
				    what, (unsigned long)st.st_size, errno);
			} else {
				printf("t1: %-10s mmap shared %lu = %lx\n",
				    what, (unsigned long)st.st_size, (unsigned long)m);
				munmap(m, (size_t)st.st_size);
			}
		} else {
			printf("t1: %-10s fstat failed (errno %d)\n", what, errno);
		}
	}
	close(fd);
}

int
main(int argc, char **argv, char **envp)
{
	printf("t1: pid %d, argc %d\n", getpid(), argc);
	if (argc > 0) {
		printf("t1: argv[0] %s\n", argv[0]);
	}
	if (envp != NULL) {
		int shown = 0;
		for (int i = 0; envp[i] != NULL && i < 32; i++) {
			printf("t1: env %s\n", envp[i]);
			shown++;
		}
		printf("t1: %d variables\n", shown);
	} else {
		printf("t1: no environment at all\n");
	}

	if (argc > 1) {
		for (int i = 1; i < argc; i++) {
			char *av[2];
			pid_t pid;
			int status = 0;

			show("path", argv[i]);

			/* exec it from a child: ENOENT there is the kernel's own answer,
			 * not this program's guess */
			av[0] = argv[i];
			av[1] = NULL;
			pid = fork();
			if (pid == 0) {
				execve(av[0], av, envp);
				printf("t1: %-10s exec failed (errno %d)\n", "exec", errno);
				_exit(127);
			}
			if (pid < 0) {
				printf("t1: %-10s fork failed (errno %d)\n", "exec", errno);
			} else if (wait4(pid, &status, 0, NULL) == pid) {
				printf("t1: %-10s status 0x%x%s\n", "exec", status,
				    WIFEXITED(status) ? "" : " (signal)");
			}
		}
	} else {
		show("cache dir", "/System/Library/Caches/com.apple.dyld");
		show("cryptex", "/System/Cryptexes/OS");
		show("preboot", "/private/preboot/Cryptexes/OS");
		show("cache", "/System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64e");
		show("cache x1", "/System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64e_x1");
		show("cryptex cache", "/System/Cryptexes/OS/System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64e");
	}

	printf("t1: done\n");
	/* exit, do not park: init then reaches its halt and the loader keeps our
	 * log; parking here made the loader reset the device and take it with it */
	return 0;
}
