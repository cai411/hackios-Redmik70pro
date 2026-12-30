"""One z21b RAM2c test on the z21a kernel, isolated from all previous captures."""
import sys
import manet_z21a_session as shared

VERSION='z21b'
APFS='5d8e335dd4ce81a61c6857de684a6c70fd8a65b819e294c26dbce9251494e08e'

def verified_digest(inputs):
    return shared.check_volume(inputs,VERSION,APFS)

if __name__=='__main__':
    if sys.argv[1:]==['--verify-only']:shared.offline(VERSION,APFS)
    elif sys.argv[1:]==['--once']:shared.once(VERSION,APFS)
    else:raise SystemExit('select --verify-only or --once')
