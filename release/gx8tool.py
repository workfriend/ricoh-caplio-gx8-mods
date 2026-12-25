#!/usr/bin/env python3
"""gx8tool: make SD-card files for the Sea&Sea DX-8000G / Ricoh Caplio GX8.

  Snap mod   Caplio GX8 snap distances: FOCUS menu gets 1M 1.5M 2M 2.5M 5M (patched Ricoh GX8 1.12 firmware)
  Ricoh ID   Sea&Sea DX-8000G only: EXIF DSC_Maker/DSC -> RICOH/Caplio GX8 (one setting, no firmware change)

Needs only Python 3 (no other installs) and Ricoh's Caplio GX8 firmware updater 1.12, gx8-112.exe, which you
supply (not included). Put it next to this script, or the tool asks for its location. It is checked by sha256:
  d53ed193ddde9213a6a477bd5b821a175620aee79f101a667075d28c2b0c9bd2  gx8-112.exe

  python3 gx8tool.py                       interactive: pick a step, it writes the file to your SD card
  python3 gx8tool.py --list                list the steps
  python3 gx8tool.py STEP --card PATH      write one step's file to the SD card mounted at PATH
  python3 gx8tool.py --all DIR             write every step into DIR/<step>/
  python3 gx8tool.py ... --exe PATH        use the updater at PATH
  python3 gx8tool.py --check ADJROM.DAT    check a settings backup made by ricoh-id-1-backup
"""
import base64, glob, hashlib, os, string, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
EXE_SHA = 'd53ed193ddde9213a6a477bd5b821a175620aee79f101a667075d28c2b0c9bd2'     # gx8-112.exe (Ricoh GX8 1.12 updater)
L3_SHA = 'ef4195792b6250e06b4b25bae6d4d7259f18d1b9047b7c9c9c06170ec4135f6d'      # lrflect3 (stock firmware 1.12)
L7_SHA = '033354508f3f51290e60cb321d3948c6a5ef3b61a775efc4b77e10bf181fdb6a'      # lrflect7 (Ricoh adjust file)
MOD_SHA = '4be334fb3082673f75b0d93436d0180d7df63db828b20cbac631b6910a84cc7c'   # snap-mod firmware (the build tested on hardware)
PATCH = 'eNqNkD9oE1Ecx7/v3Z13yfPSSzwvZ6pwxQhRiiYadZFSktJYIypS0aJC2ik4BcQOASFI0SBOjoKDgxC0YwoODcRFHBx6m6LCDQ4u6g3i9Q/2fHdX7KKkDz6P7+/7+76/EI6+QGKKunMbY048R8D2LkMoPIm8tTfb3gkH0mTfnVuFcFKFEHrj0drZ9TFHylGeewehvDvMzfJc+VmQ4965y2Gu9vvW9n4XHoW52gaEi3a0X2z6C7EslPuVBlAddTg5asv143dTR6SP9BD269XDFbPSWMpDhHpD4V0FlovVQpfweWSZtEyLeoubP3r5JRcJb9HPQuYdvX0gS27mS69s+Ri147BQ4K5R6qyIRdJslBY+uM0urJ5bTdWHz6ZMTptOpUoPbdLOtGh7hp+pYaL+9rro+f63UazImUufJSbYQrnGYI47gNbTkDxV4DxH8vQV7LndAZTHYAYA3wcIDYag7AL/gU9AVEKWgvo7wpFD5qUODQr+Vfv+ZB+xqwoeRL80QqH/6nLeg6XPg5lnODXOAti+InTPCvv/67F0YxBEJQf5zVUSJ8lQJbbmrTp2rYjm38uw9PwOaO2A+4OIjkdspogsf1RnIEN3vkL0nvr3MDQ/Eapprn4GanMdRlKFyNKaAiP9OlB5GcbwWuT9Aa2Et/o='       # zlib+base64 of [offset u32][len u16][bytes]... : this project's code only

# ---------------------------------------------------------------- steps
HEAD = ['X12C0', 'X12C0']
SET = lambda off, val: HEAD + ['UEEF1', f'V{off:04X}', f'W{val:04X}', 'UEE00']
STEPS = [  # name, kind, payload, description
    ('snapmod-install',         '3', 'mod',            'Snap mod  Install: FOCUS menu gets 1M 1.5M 2M 2.5M 5M (firmware)'),
    ('snapmod-uninstall',       '3', 'stock',          'Snap mod  Uninstall: back to Ricoh stock firmware 1.12'),
    ('ricoh-id-1-backup',       '7', HEAD + ['UEE52'], 'Ricoh ID  DX-8000G: back up settings to ADJROM.DAT (read only, do first)'),
    ('ricoh-id-2-swap',         '7', SET(0xAC, 0),     'Ricoh ID  DX-8000G: swap Sea&Sea -> Ricoh (EXIF RICOH / Caplio GX8)'),
    ('ricoh-id-undo',           '7', SET(0xAC, 1),     'Ricoh ID  DX-8000G: undo, back to Sea&Sea (DSC_Maker / DSC)'),
    ('ricoh-id-restore-backup', '7', HEAD + ['UEE53'], 'Ricoh ID  DX-8000G: restore ADJROM.DAT (must also be on the card)'),
]

# ---------------------------------------------------------------- LHA (-lh5-) reader for Ricoh's updater
NC, NT, TBIT, CBIT = 510, 19, 5, 9


class Bits:
    def __init__(self, data): self.d, self.pos, self.buf, self.n = data, 0, 0, 0

    def peek(self, k):
        while self.n < k:
            self.buf = (self.buf << 8) | (self.d[self.pos] if self.pos < len(self.d) else 0)
            self.pos += 1; self.n += 8
        return (self.buf >> (self.n - k)) & ((1 << k) - 1)

    def skip(self, k): self.peek(k); self.n -= k; self.buf &= (1 << self.n) - 1

    def get(self, k):
        if k == 0: return 0
        v = self.peek(k); self.skip(k); return v


def _table(lens):
    if isinstance(lens, tuple): return lens
    t, code, prev = [None] * 65536, 0, 0
    for l, s in sorted((l, s) for s, l in enumerate(lens) if l):
        code <<= l - prev; prev = l
        lo = code << (16 - l)
        t[lo:lo + (1 << (16 - l))] = [(s, l)] * (1 << (16 - l))
        code += 1
    return ('tab', t)


def _sym(bits, t):
    if t[0] == 'single': return t[1]
    s, l = t[1][bits.peek(16)]; bits.skip(l); return s


def _pt_len(bits, nn, nbit, special):
    n = bits.get(nbit)
    if n == 0: return ('single', bits.get(nbit))
    lens, i = [0] * nn, 0
    while i < n:
        c = bits.get(3)
        if c == 7:
            while bits.get(1): c += 1
        lens[i] = c; i += 1
        if i == special:
            for _ in range(bits.get(2)): lens[i] = 0; i += 1
    return lens


def _c_len(bits, pt):
    n = bits.get(CBIT)
    if n == 0: return ('single', bits.get(CBIT))
    lens, i = [0] * NC, 0
    while i < n:
        c = _sym(bits, pt)
        if c <= 2:
            for _ in range(1 if c == 0 else bits.get(4) + 3 if c == 1 else bits.get(CBIT) + 20): lens[i] = 0; i += 1
        else:
            lens[i] = c - 2; i += 1
    return lens


def lh5(data, size):
    bits, out, left = Bits(data), bytearray(), 0
    while len(out) < size:
        if left == 0:
            left = bits.get(16)
            pt = _table(_pt_len(bits, NT, TBIT, 3))
            ct = _table(_c_len(bits, pt))
            pt = _table(_pt_len(bits, 14, 4, -1))
        left -= 1
        c = _sym(bits, ct)
        if c < 256:
            out.append(c)
        else:
            j = _sym(bits, pt)
            if j: j = (1 << (j - 1)) + bits.get(j - 1)
            start = len(out) - j - 1
            for k in range(c - 253): out.append(out[start + k])
    return bytes(out[:size])


def crc16(d):
    c = 0
    for b in d:
        c ^= b
        for _ in range(8): c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def lha_extract(blob, want):
    i = blob.find(b'-lh') - 2
    while 0 <= i < len(blob) - 24 and blob[i + 20] == 2:
        hsize = struct.unpack('<H', blob[i:i + 2])[0]
        if hsize == 0: break
        method = blob[i + 2:i + 7]
        psize, osize = struct.unpack('<II', blob[i + 7:i + 15])
        crc = struct.unpack('<H', blob[i + 21:i + 23])[0]
        name, p = b'', i + 24
        n = struct.unpack('<H', blob[p:p + 2])[0]; p += 2
        while n:
            if blob[p] == 1: name = blob[p + 1:p + n - 2]
            p += n - 2
            n = struct.unpack('<H', blob[p:p + 2])[0]; p += 2
        packed = blob[i + hsize:i + hsize + psize]
        if name == want.encode():
            d = lh5(packed, osize) if method == b'-lh5-' else packed
            if crc16(d) != crc: raise SystemExit(f'{want}: CRC error while unpacking the updater')
            return d
        i += hsize + psize
    raise SystemExit(f'{want} not found in the updater')


# ---------------------------------------------------------------- building the files
def sha(b): return hashlib.sha256(b).hexdigest()


def checksum(p, load): return sum(b * (2 + (load + i) % 6) for i, b in enumerate(p)) & 0xffffffff


def type5(l7, lines):
    hdr = bytearray(l7[:0x200])
    payload = b''.join(l.encode() + b'\r\n' for l in lines)
    load = struct.unpack('>I', hdr[0x20:0x24])[0]
    struct.pack_into('>III', hdr, 0x24, len(payload), struct.unpack('>I', hdr[0x28:0x2c])[0], len(payload) + 0x200)
    struct.pack_into('>I', hdr, 0x30, checksum(payload, load))
    return bytes(hdr) + payload


def modded(l3):
    fw = bytearray(l3)
    raw, p = zlib.decompress(base64.b64decode(PATCH)), 0
    while p < len(raw):
        off, n = struct.unpack('>IH', raw[p:p + 6]); p += 6
        fw[0x200 + off:0x200 + off + n] = raw[p:p + n]; p += n
    struct.pack_into('>I', fw, 0x30, checksum(fw[0x200:], struct.unpack('>I', fw[0x20:0x24])[0]))
    if sha(fw) != MOD_SHA: raise SystemExit('patched firmware does not match the tested build: refusing')
    return bytes(fw)


def load_ricoh(exe=None, ask=False):
    cands = [exe] if exe else [os.path.join(HERE, 'gx8-112.exe'), os.path.join(HERE, '..', 'firmware', 'gx8-112.exe'),
                               os.path.join(os.getcwd(), 'gx8-112.exe')]
    path = next((c for c in cands if c and os.path.exists(c)), None)
    if path is None and ask:
        print('Ricoh\'s GX8 1.12 updater (gx8-112.exe) is needed and is not included with this tool.')
        path = input('Path to gx8-112.exe (you can drag the file into this window): ').strip().strip('"\'')
        path = os.path.expanduser(path.replace('\\ ', ' '))
    if not path or not os.path.exists(path):
        raise SystemExit('Ricoh\'s GX8 1.12 updater gx8-112.exe is required (not included).\n'
                         'Put it next to gx8tool.py or pass --exe PATH. Expected sha256:\n  ' + EXE_SHA)
    blob = open(path, 'rb').read()
    if sha(blob) != EXE_SHA:
        raise SystemExit(f'{path} is not Ricoh\'s GX8 1.12 updater (sha256 {sha(blob)[:16]}..., expected {EXE_SHA[:16]}...)')
    l3, l7 = lha_extract(blob, 'lrflect3'), lha_extract(blob, 'lrflect7')
    if sha(l3) != L3_SHA or sha(l7) != L7_SHA: raise SystemExit('unexpected files inside the updater')
    print(f'Using {path} (sha256 verified)')
    return l3, l7


def build(step, l3, l7):
    name, kind, payload, _ = next(s for s in STEPS if s[0] == step)
    if kind == '7': return 'LRFLECT7', type5(l7, payload)
    return 'LRFLECT3', modded(l3) if payload == 'mod' else l3


# ---------------------------------------------------------------- SD card
def find_cards():
    roots = glob.glob('/Volumes/*') + glob.glob('/media/*/*') + glob.glob('/run/media/*/*')
    if os.name == 'nt': roots += [f'{d}:\\' for d in string.ascii_uppercase if os.path.exists(f'{d}:\\DCIM')]
    return [r for r in roots if os.path.isdir(os.path.join(r, 'DCIM')) or os.path.isdir(os.path.join(r, 'TEMPLATE'))]


def write_card(card, fname, data):
    old = [f for f in os.listdir(card) if f.upper().startswith('LRFLECT') or f.upper() == 'SCRIPT.JC8' or f.startswith('._LRFLECT')]
    for f in old:
        os.remove(os.path.join(card, f)); print(f'  removed old {f}')
    with open(os.path.join(card, fname), 'wb') as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    if open(os.path.join(card, fname), 'rb').read() != data: raise SystemExit('verify after write FAILED')
    print(f'  wrote {fname} ({len(data)} bytes) to {card}, verified')


def camera_steps(step):
    print(f"""
On the camera:
  1. Full battery. Put the card in.
  2. Mode dial to SETUP, hold UP and the Telephoto (T, zoom-in) button, power on.
  3. Confirm the prompt. Do NOT power off or open the battery door while it says REWRITING PROGRAM.
     The camera turns itself off when done.
  4. Afterwards delete {'LRFLECT3' if step.startswith('snapmod') else 'LRFLECT7'} from the card.""")
    if step == 'ricoh-id-1-backup':
        print('  5. Copy ADJROM.DAT from the card somewhere safe and run:  python3 gx8tool.py --check ADJROM.DAT')
    if step == 'snapmod-install':
        print('  Test: MENU -> FOCUS scrolls; pick 5M, reopen FOCUS, shoot; power off, the lens retracts.')


def check_adjrom(path):
    d = open(path, 'rb').read()
    w = lambda o: struct.unpack('>H', d[o:o + 2])[0]
    ok = len(d) == 8192 and d[0] in (0xAA, 0x55)
    print(f'{path}: {len(d)} bytes, first byte {d[0]:#04x} ->', 'OK' if ok else 'BAD BACKUP: do not write anything')
    if ok:
        print(f'  branding flag +0xAC = {w(0xAC)}  (1 = Sea&Sea/generic, 0 = Ricoh)')
        print(f'  snap word +0x892 = {w(0x892)} ({1024 / w(0x892):.2f} m), infinity word +0x894 = {w(0x894)}' if w(0x892) else '')


def interactive(l3, l7):
    print(__doc__.split('\n\n')[0], '\n')
    for i, s in enumerate(STEPS, 1): print(f'  {i}. {s[3]}')
    c = input('\nStep number (Enter to quit): ').strip()
    if not c: return
    step = STEPS[int(c) - 1][0]
    fname, data = build(step, l3, l7)
    cards = find_cards()
    print('\nSD cards found:' if cards else '\nNo SD card with a DCIM folder found.')
    for i, r in enumerate(cards, 1): print(f'  {i}. {r}')
    t = input('Card number, or a folder path to save to: ').strip()
    dest = cards[int(t) - 1] if t.isdigit() and 0 < int(t) <= len(cards) else os.path.expanduser(t)
    if not os.path.isdir(dest): raise SystemExit(f'{dest}: not a folder')
    write_card(dest, fname, data)
    camera_steps(step)
    print('\nEject the card safely before removing it.')


def main(a):
    exe = a[a.index('--exe') + 1] if '--exe' in a else None
    if '--check' in a: return check_adjrom(a[a.index('--check') + 1])
    if '--list' in a:
        for s in STEPS: print(f'{s[0]:26s} {s[3]}')
        return
    l3, l7 = load_ricoh(exe, ask=not any(x in a for x in ('--all', '--card')))
    if '--all' in a:
        out = a[a.index('--all') + 1]
        for s in STEPS:
            fname, data = build(s[0], l3, l7)
            os.makedirs(os.path.join(out, s[0]), exist_ok=True)
            open(os.path.join(out, s[0], fname), 'wb').write(data)
            print(f'{s[0]:28s} {fname}  sha256 {sha(data)[:16]}')
        return
    if '--card' in a:
        names = [x for x in a if x in {s[0] for s in STEPS}]
        if len(names) != 1:
            raise SystemExit('name exactly one step to write (see --list), e.g.: gx8tool.py snapmod-install --card PATH')
        step = names[0]
        fname, data = build(step, l3, l7)
        write_card(a[a.index('--card') + 1], fname, data)
        return camera_steps(step)
    interactive(l3, l7)


if __name__ == '__main__':
    main(sys.argv[1:])
