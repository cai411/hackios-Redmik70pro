"""_summary_

Print regions of dyld's DyldProcessConfig.cpp around a keyword, to see how the
dyld cache is located and what each failure means.
"""
import sys

SRC = r'C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup\ref\dyld-src\DyldProcessConfig.cpp'


def main():
	kw = sys.argv[1].encode()
	before = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
	after = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
	limit = int(sys.argv[4]) if len(sys.argv) > 4 else 3
	data = open(SRC, 'rb').read()
	at = 0
	shown = 0

	while shown < limit:
		i = data.find(kw, at)

		if i < 0:
			break

		s = data.rfind(b'\n', 0, max(0, i - before))
		print('===== offset %d =====' % i)
		print(data[s:i + after].decode('utf8', 'replace'))
		at = i + 1
		shown += 1


main()
