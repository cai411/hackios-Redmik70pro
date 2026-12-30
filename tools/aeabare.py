"""_summary_

Decrypt a bare .aea file (an AEA1 archive taken out of the IPSW, not inside one).

hk/darwin/tools/aea.py expects the IPSW zip and reads a member of it; the
archive itself is the same bytes when it sits alone in a file, so a Member that
starts at zero and spans the whole file is enough. LZFSE is only needed when the
root header says the file's segments are compressed ('e'); a stored archive
decrypts with AES-CTR alone.

  aeabare.py info ARCHIVE.aea
  aeabare.py decrypt ARCHIVE.aea OUT [CLUSTER]
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AEA = os.path.join(HERE, '..', 'hk', 'darwin', 'tools', 'aea.py')

spec = importlib.util.spec_from_file_location('aea', AEA)
aea = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aea)


class Whole:
	"""the archive is the whole file: member offset 0, member size the file size"""

	def __init__(self, source, name=None):
		self.source = source
		self.start = 0
		self.size = source.size
		self.at = 0
		self.stream = None

	def seek(self, at):
		self.at = at
		self.stream = None

	def read(self, n):
		if self.stream is None:
			self.stream = self.source.stream(self.start + self.at, self.start + self.size - 1)

		out = b''

		while len(out) < n:
			chunk = self.stream.read(n - len(out))

			if not chunk:
				break

			out += chunk

		self.at += len(out)

		return out


aea.Member = Whole


def main():
	if len(sys.argv) < 3:
		sys.exit(__doc__)

	source = aea.Source(sys.argv[2])

	if sys.argv[1] == 'info':
		_, meta, _, _, info = aea.open_archive(source, None)

		for key, value in meta.items():
			print('%s: %r' % (key, value[:100]))

		print(info)
	else:
		start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
		aea.decrypt(source, None, sys.argv[3], start)


main()
