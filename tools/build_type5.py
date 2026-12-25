"""Build / verify GX8 (JC8) type-5 adjust-engine update files (LRFLECTn).

Type-5 file = 512-byte header copied from Ricoh's lrflect7, then CRLF lines for the
adjustment engine (X12C0, UEEF1, V/W pairs, UEE..). Header fields patched:
  0x24 payload length, 0x2c total file size, 0x30 checksum = sum p[i]*(2+(load+i)%6), load = hdr[0x20] (0).

usage:
  build_type5.py selftest                 rebuild Ricoh lrflect7 from its own text, must be byte-identical
  build_type5.py build OUT LINE [LINE..]  write a type-5 file with the given engine lines
  build_type5.py check FILE               run the camera's acceptance checks (0x26404 / 0x2675c) on FILE
"""
import struct, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
RICOH7 = os.path.join(HERE, '..', 'firmware', 'gx8-112_extracted', 'Caplio GX8 Update', 'Firmware rel 1.12', 'lrflect7')
MAGIC = b'R_JC8_REFLECTOR\x00'


def checksum(payload, load):
    return sum(b * (2 + (load + i) % 6) for i, b in enumerate(payload)) & 0xffffffff


def build(lines, template=None):
    hdr = bytearray((template or open(RICOH7, 'rb').read())[:0x200])
    for l in lines:
        assert len(l) == 5 and l.isalnum(), f'engine tokens are exactly 5 alnum chars: {l!r}'
    payload = b''.join(l.encode('ascii') + b'\r\n' for l in lines)
    load = struct.unpack('>I', hdr[0x20:0x24])[0]
    struct.pack_into('>I', hdr, 0x24, len(payload))
    struct.pack_into('>I', hdr, 0x2c, len(payload) + 0x200)
    struct.pack_into('>I', hdr, 0x30, checksum(payload, load))
    return bytes(hdr) + payload


def check(data):
    """Mirror of the GX8 1.12 scanner path for one file. Returns list of problems (empty = accepted)."""
    p = []
    h = data[:0x200]
    if bytes(b & 0x7f for b in h[:16]) != MAGIC: p.append('magic != R_JC8_REFLECTOR (0x5621c)')
    if h[0x10] != 5: p.append(f'type byte 0x10 = {h[0x10]} (want 5 -> 0x2675c)')
    if h[0x11] != 3: p.append(f'byte 0x11 = {h[0x11]} (0x2675c wants 3)')
    load, n, _, size, ck = struct.unpack('>IIIII', h[0x20:0x34])
    if size != len(data): p.append(f'hdr size {size} != file size {len(data)} (0x26514)')
    if checksum(data[0x200:0x200 + n], load) != ck: p.append('checksum mismatch (0x2653c)')
    if 0x200 + n != len(data): p.append('payload length does not reach end of file')
    return p


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'selftest':
        orig = open(RICOH7, 'rb').read()
        lines = orig[0x200:].decode('ascii').split('\r\n')
        assert lines[-1] == ''
        rebuilt = build(lines[:-1], orig)
        print('rebuild identical:', rebuilt == orig, '| check:', check(orig) or 'OK')
        sys.exit(0 if rebuilt == orig else 1)
    elif cmd == 'build':
        out = sys.argv[2]
        data = build(sys.argv[3:])
        probs = check(data)
        if probs: sys.exit('refusing to write: ' + '; '.join(probs))
        open(out, 'wb').write(data)
        print(out, len(data), 'bytes, checksum', data[0x30:0x34].hex(), '| check: OK')
    elif cmd == 'check':
        print(check(open(sys.argv[2], 'rb').read()) or 'OK')
