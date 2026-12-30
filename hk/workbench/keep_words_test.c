/*
 * keep_words 边界二分宿主测试。
 * 忠实复刻：fakekernel 的 PE_parse_boot_arg_str/PE_parse_boot_argn（host 桩）
 *            + loader_return.c 修复后的 keep_words 解析与匹配逻辑（去掉 static 缓存以便多串测试）。
 * 目的：确认长串不再被截断、词数封顶、匹配行为正确，为上机验证前的静态确认。
 */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>

/* ---- 忠实复刻 fakekernel 的 PE_parse_boot_argn ---- */
static const char *g_boot_args = "";

static int
PE_parse_boot_argn(const char *name, void *value, int size)
{
	size_t n = strlen(name);

	for (const char *a = g_boot_args; *a != 0;) {
		const char *end = strchr(a, ' ');
		size_t length = end ? (size_t)(end - a) : strlen(a);

		if (length > n && strncmp(a, name, n) == 0 && a[n] == '=') {
			/* 忠实复刻真实内核：字符串参数直接 strncpy 到目标并保证空终止，无中间缓冲截断 */
			size_t vlen = length - n - 1;

			if (vlen > (size_t)(size - 1)) {
				vlen = (size_t)(size - 1);
			}
			memcpy(value, a + n + 1, vlen);
			((char *)value)[vlen] = 0;
			return 1;
		}
		a += length;
		while (*a == ' ') {
			a++;
		}
	}
	return 0;
}

static int
PE_parse_boot_arg_str(const char *name, char *value, int size)
{
	return PE_parse_boot_argn(name, value, size);
}

/* ---- 修复后的 keep_words 解析（复制自 loader_return.c loader_keep_wanted） ---- */
#define KW_WORDS 512
#define KW_MAX    24

typedef struct {
	const char *ptr;
	size_t      len;
} kw_word_t;

/* 每次解析（真实内核只解析一次；测试用每次解析验证边界行为，等价） */
static int
kw_parse(char *words_buf, size_t words_size, kw_word_t *out, int *count_out)
{
	int word_count = 0;

	if (!PE_parse_boot_arg_str("keep_words", words_buf, (int)words_size)) {
		words_buf[0] = 0;
	}
	for (const char *w = words_buf; *w != 0 && word_count < KW_MAX;) {
		const char *end = w;

		while (*end != 0 && *end != ',') {
			end++;
		}
		if (end != w) {
			out[word_count].ptr = w;
			out[word_count].len = (size_t)(end - w);
			word_count++;
		}
		w = *end == ',' ? end + 1 : end;
	}
	*count_out = word_count;
	return word_count;
}

static int
kw_match(const kw_word_t *words, int count, const char *line)
{
	for (int i = 0; i < count; i++) {
		const char *w = words[i].ptr;
		size_t n = words[i].len;

		for (const char *l = line; n != 0 && *l != 0; l++) {
			if (strncmp(l, w, n) == 0) {
				return 1;
			}
		}
	}
	return 0;
}

/* ---- 边界二分用例 ---- */
static int g_fail = 0;

static void
run_case(const char *name, const char *kw, int expect_count)
{
	char words[KW_WORDS];
	char args[600];
	kw_word_t table[KW_MAX];
	int count = 0;

	snprintf(args, sizeof(args), "debug=0x8 keep_words=%s ustacks=PosterBoard", kw ? kw : "");
	g_boot_args = args;

	kw_parse(words, sizeof(words), table, &count);

	printf("[%s] keep_words=\"%s\" -> %d 词\n", name, kw ? kw : "(空)", count);
	for (int i = 0; i < count && i < 6; i++) {
		printf("    词[%d] len=%zu \"%.*s\"\n", i, table[i].len, (int)table[i].len, table[i].ptr);
	}
	if (count > 6) {
		printf("    ... 共 %d 词（封顶 %d）\n", count, KW_MAX);
	}

	/* 匹配行为：构造一行含第 0 个词，应命中；不含任何词的行应不命中 */
	if (count > 0) {
		char hit[256];
		snprintf(hit, sizeof(hit), "some log line containing %.*s here", (int)table[0].len, table[0].ptr);
		if (!kw_match(table, count, hit)) {
			printf("    FAIL: 含词的行未命中\n");
			g_fail++;
		}
	}
	char miss[] = "a line with no matching keyword at all";
	if (kw_match(table, count, miss)) {
		/* 空串或无词时不应命中；有词时若 miss 碰巧含某词算误报，这里仅对 count==0 检查 */
		if (count == 0) {
			printf("    FAIL: 无词时误命中\n");
			g_fail++;
		}
	}

	if (expect_count >= 0 && count != expect_count) {
		printf("    FAIL: 期望 %d 词，实际 %d\n", expect_count, count);
		g_fail++;
	}
	printf("\n");
}

int
main(void)
{
	/* 1. 空串 */
	run_case("空串", "", 0);

	/* 2. 单词 */
	run_case("单词", "poster", 1);

	/* 3. 成功版短串（26 字符，3 词） */
	run_case("成功版短串", "PosterBoard,poster,wakelog", 3);

	/* 4. 失败版长串（125 字符，15 词）—— 修复后应完整解析，不截断 */
	run_case("失败版长串",
		"hakios,inject,loaded,SpringBoard,backboardd,PosterBoard,poster,report,store,extension,pkd,framebuffer,display,prewarm,wakelog",
		15);

	/* 5. 超长串（约 300 字符，词数 < 24 且 < 512 字符，应完整解析） */
	run_case("超长串",
		"alpha,beta,gamma,delta,epsilon,zeta,eta,theta,iota,kappa,lambda,mu,nu,xi,omicron,pi,rho,sigma,tau,upsilon,phi,chi,psi,omega,extra",
		25); /* 25 词，超过 24 封顶，应得 24 */

	/* 6. 超长字符（> 512，PE_parse_boot_arg_str 的 64 字符中转截断，但目标缓冲 512 应拿到 63 字符；词数受影响） */
	{
		/* 构造一个 > 512 字符的串：30 个 10 字符词 */
		char big[1200];
		int n = 0;

		for (int i = 0; i < 30; i++) {
			n += snprintf(big + n, sizeof(big) - n, "%s%s", i ? "," : "", "abcdefghij");
		}
		run_case("超长字符", big, -1); /* 词数不固定，只看不崩溃、有解析 */
	}

	printf("=== %s ===\n", g_fail == 0 ? "全部通过" : "存在失败");
	return g_fail == 0 ? 0 : 1;
}
