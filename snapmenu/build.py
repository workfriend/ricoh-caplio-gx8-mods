"""Build GX8 1.12 (DX-8000G) firmware with an extended FOCUS menu (SNAP distances).

usage: build.py A|B      -> out/LRFLECT3_<v>  (type-2 main firmware update, Ricoh header)
       build.py selftest -> rebuilds stock lrflect3 byte-identically from its own payload

Variant A: AF MF 1M 1.5M 2M 2.5M 5M inf     (2.5M = stock snap)
Variant B: AF MF SNAP inf 1M 1.5M 2M 5M     (SNAP = stock 2.5 m)
Scene modes get the same list without MF (scene has no MF); Landscape has no FOCUS row (fixed inf, stock).

v3 (2026-12-25): normal still (green), A/M and scene menus. Generic hooks take a per-list table S
(r1) = [cmap[0..8]: mode per 1-based cursor][n][fallback cursor][0][ktab ptr]; normal and A/M share S8.
Mechanism: focus mode stays 0..3 (0x1b058). On OK, hook_commit writes the chosen SNAP word into the RAM
calibration store (*0x1373a8)+0x892, read by the stock snap routine 0x33144. Words = inf + (orig-inf)*2.5/d.
Resets at power-on. Drop-down drawer 0x1135b0: FOCUS (item 2) with >4 entries -> stock scrolling path.
"""
import os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')   # Ricoh's updater is extracted into firmware/ (see firmware/README.md)
STOCK = os.path.join(ROOT, 'firmware', 'gx8-112_extracted', 'Caplio GX8 Update', 'Firmware rel 1.12', 'lrflect3')
B = 0x1c000

# Ricoh menu font glyph codes (P1 encoding, same as the GRD/500G menus) for the characters the new labels use
GLYPH = {'1': 0x0d, '2': 0x0e, '5': 0x11, '.': 0x0a, 'M': 0x23}


def enc(label):
    """menu string = (1, glyph) pairs + 0x0000"""
    return b''.join(bytes([1, GLYPH[c]]) for c in label) + b'\0\0'

# --- firmware facts (GX8 1.12, static, see NOTES.md) ---
FOCUS_GET, FOCUS_SET = 0x5e37c, 0x5e308
STOREPTR = 0x1373a8
# menu: FOCUS row (12 B: label, list, count, cursor), stock list/count, fill sites (bl getter -> strb cursor),
# commit (map-lookup 'ldrb r0,[r1,r0]', bl setter, map pool, stock map), drawer site (variant, expected bytes)
MENUS = {
    'normal': dict(row=0x17d108, list=0x17bc30, n=4, fills=[(0x4eeaa, 0x4eec8), (0x4f19a, 0x4f1b8)],
                   commit=(0x4f3e0, 0x4f3e2, 0x4f50c, 0x17a3e9), dd=(0x1135e8, 'v06', '2802d05b'), mf=True),
    'am':     dict(row=0x17dbf4, list=0x17bc30, n=4, fills=[(0x50a52, 0x50a70)],
                   commit=(0x50e8c, 0x50e8e, 0x50fd0, 0x17a3e9), dd=(0x113644, 'v06', '2802d02d'), mf=True),
    'scene':  dict(row=0x17d7bc, list=0x17bc40, n=3, fills=[(0x500aa, 0x500be)],
                   commit=(0x5030c, 0x5030e, 0x503a0, 0x17a3ee), dd=(0x1136f4, 'v3', '2802d09b'), mf=False),
}
DD_SCROLL, DD_STOCK_V06, DD_STOCK_V3 = 0x113754, 0x1136a4, 0x113630
# free space: factory-only code. 0xb1708/0xb1834 SDRAM dump (only from the F handler), and the whole
# F adjust-command handler 0xb14e4 (only caller: letter dispatcher 0x48e92; no Ricoh/restore file uses F).
NEUTER = [(0xb1708, 'b5f0'), (0xb1834, 'b5b0'), (0xb14e4, 'b598')]   # -> return -1
CODE_CAVE = (0xb14ea, 0xb1660)          # F handler body + pool
CAVES = [(0xb170e, 0xb1790), (0xb183a, 0xb18bc), (0xb1932, 0xb1a3c)]   # data
LBL = dict(AF=0x14f6b4, MF=0x14f6d8, SNAP=0x14f6fc, INF=0x14f720)
K = {'1M': 10240, '1.5M': 6827, '2M': 5120, '2.5M': 4096, '5M': 2048}   # 2.5/d in Q12

VARIANTS = {
    'A': ['AF', 'MF', '1M', '1.5M', '2M', '2.5M', '5M', 'INF'],
    'B': ['AF', 'MF', 'SNAP', 'INF', '1M', '1.5M', '2M', '5M'],
}
MODE = {'AF': 0, 'MF': 1, 'SNAP': 2, 'INF': 3}

ASM = r'''
    .syntax unified
    .cpu arm7tdmi
    .thumb
    .equ FOCUS_GET, {FOCUS_GET:#x}
    .equ FOCUS_SET, {FOCUS_SET:#x}
    .text
    .global hook_commit, hook_load, hook_dd, hook_dd_v3, S8, S7, orig
@ ---- drop-down layout. bl from the drawer site 'cmp r0,#2; beq stock'. in: r0 = item, r6 = desc.
@      r0/r1 must survive for the following stock compares; r2/r3 are scratch there.
    .thumb_func
hook_dd_v3:
    ldr r3, ={DD_STOCK_V3:#x}+1
    b 0f
    .thumb_func
hook_dd:
    ldr r3, ={DD_STOCK_V06:#x}+1
0:  cmp r0, #2
    bne 1f
    ldr r2, [r6, #0]        @ rows
    ldrb r2, [r2, #20]      @ rows[1].count (FOCUS)
    cmp r2, #5
    blt 2f                  @ stock 3/4-entry list -> stock layout
    movs r5, #0             @ first slot 0
    adds r4, r2, #0         @ entries -> stock scrolling path (as PIC QUALITY)
    ldr r3, ={DD_SCROLL:#x}+1
2:  bx r3
1:  bx lr
@ ---- commit. site: ldrb r0,[rX,#21]; ldr r1,=S; nop; bl hook_commit.  in: r0 = cursor, r1 = S
    .thumb_func
hook_commit:
    push {{r4, r5, lr}}
    movs r4, r0
    movs r5, r1
    ldrb r0, [r1, r0]       @ mode = cmap[cursor]
    cmp r0, #2
    bne 1f
    movs r0, r4
    bl calc                 @ r0 = word (r1 = S)
    push {{r0}}
    bl snapinit             @ r3 = &snap word
    pop {{r0}}
    strh r0, [r3]
    movs r0, #2
1:  bl FOCUS_SET
    pop {{r4, r5, pc}}
@ ---- fill. site: ldr r1,=S; bl hook_load; b strb.  in: r1 = S. out: r0 = 1-based cursor
    .thumb_func
hook_load:
    push {{r4, r5, r6, r7, lr}}
    movs r6, r1
    bl FOCUS_GET
    movs r7, r0             @ mode
    bl snapinit
    ldrh r5, [r3]           @ current snap word
    movs r4, #1
5:  ldrb r0, [r6, r4]
    cmp r0, r7
    bne 6f
    cmp r7, #2
    bne 7f                  @ AF/MF/inf: first entry with that mode
    movs r0, r4
    movs r1, r6
    bl calc
    cmp r0, r5
    beq 7f
6:  adds r4, #1
    ldrb r0, [r6, #9]       @ n
    cmp r4, r0
    bls 5b
    ldrb r4, [r6, #10]      @ not in the list: fallback (stock 2.5 m entry)
7:  movs r0, r4
    pop {{r4, r5, r6, r7, pc}}
@ ---- out: r3 = &store[0x892], r2 = original snap word (saved on first use), r1 = inf word. clobbers r0
    .thumb_func
snapinit:
    ldr r3, ={STOREPTR:#x}
    ldr r3, [r3]
    ldr r0, =0x892
    adds r3, r3, r0
    ldr r0, =orig
    ldrh r2, [r0]
    ldr r1, =0xffff
    cmp r2, r1
    bne 1f
    ldrh r2, [r3]
    strh r2, [r0]
1:  ldrh r1, [r3, #2]
    bx lr
@ ---- in: r0 = cursor, r1 = S. out: r0 = snap word (original if no distance / odd calibration). clobbers r1-r3
    .thumb_func
calc:
    push {{r4, lr}}
    lsls r4, r0, #1
    ldr r0, [r1, #12]       @ ktab
    ldrh r4, [r0, r4]
    bl snapinit
    cmp r4, #0
    beq 8f
    subs r0, r2, r1         @ span = orig - inf
    ble 8f
    lsrs r3, r0, #12
    bne 8f                  @ span >= 4096: keep original
    muls r0, r4, r0
    lsrs r0, r0, #12
    adds r0, r0, r1
    b 9f
8:  movs r0, r2
9:  pop {{r4, pc}}
    .ltorg
    .align 2
S8:  .byte {CMAP8}
     .byte {N8}, {FB8}, 0
     .word kt8
S7:  .byte {CMAP7}
     .byte {N7}, {FB7}, 0
     .word kt7
kt8: .hword {KT8}
kt7: .hword {KT7}
orig: .hword 0xffff
'''


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode: sys.exit(' '.join(a) + '\n' + r.stdout + r.stderr)
    return r.stdout


def assemble(src, org):
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/h.s', 'w').write(src)
        sh('arm-none-eabi-as', '-mbig-endian', '-mthumb', '-mcpu=arm7tdmi', '-o', f'{t}/h.o', f'{t}/h.s')
        sh('arm-none-eabi-ld', '-EB', '-Ttext', hex(org), '-o', f'{t}/h.elf', f'{t}/h.o')
        sh('arm-none-eabi-objcopy', '-O', 'binary', f'{t}/h.elf', f'{t}/h.bin')
        syms = {p[2]: int(p[0], 16) for p in (l.split() for l in sh('arm-none-eabi-nm', f'{t}/h.elf').split('\n')) if len(p) == 3}
        return open(f'{t}/h.bin', 'rb').read(), syms, sh('arm-none-eabi-objdump', '-d', f'{t}/h.elf')


def checksum(p, load):
    return sum(b * (2 + (load + i) % 6) for i, b in enumerate(p)) & 0xffffffff


def make_update(payload):
    hdr = bytearray(open(STOCK, 'rb').read()[:0x200])
    load, n = struct.unpack('>II', hdr[0x20:0x28])
    assert load == B and n == len(payload)
    struct.pack_into('>I', hdr, 0x30, checksum(payload, load))
    return bytes(hdr) + payload


def bl(src, dst):
    off = dst - (src + 4)
    assert -0x400000 <= off < 0x400000 and off % 2 == 0
    off = (off >> 1) & 0x3fffff
    return struct.pack('>HH', 0xf000 | (off >> 11), 0xf800 | (off & 0x7ff))


def b_uncond(src, dst):
    off = (dst - (src + 4)) >> 1
    assert -1024 <= off < 1024
    return struct.pack('>H', 0xe000 | (off & 0x7ff))


def table(items):
    """cmap (9 B), n, fallback cursor, ktab (9 halfwords) for one option list."""
    cmap, kt = [0] * 9, [0] * 9
    for i, n in enumerate(items):
        cmap[i + 1] = MODE.get(n, 2); kt[i + 1] = K.get(n, 0)
    fb = items.index('2.5M' if '2.5M' in items else 'SNAP') + 1
    return cmap, len(items), fb, kt


def build(v):
    stock = open(STOCK, 'rb').read()
    fw = bytearray(stock[0x200:])
    items8 = VARIANTS[v]
    items7 = [n for n in items8 if n != 'MF']
    c8, n8, fb8, k8 = table(items8)
    c7, n7, fb7, k7 = table(items7)
    j = lambda xs: ', '.join(str(x) for x in xs)
    asm = ASM.format(FOCUS_GET=FOCUS_GET, FOCUS_SET=FOCUS_SET, STOREPTR=STOREPTR, DD_SCROLL=DD_SCROLL,
                     DD_STOCK_V06=DD_STOCK_V06, DD_STOCK_V3=DD_STOCK_V3,
                     CMAP8=j(c8), N8=n8, FB8=fb8, KT8=j(k8), CMAP7=j(c7), N7=n7, FB7=fb7, KT7=j(k7))
    code, syms, dis = assemble(asm, CODE_CAVE[0])
    assert CODE_CAVE[0] + len(code) <= CODE_CAVE[1], f'code {len(code)} B too big ({CODE_CAVE[1] - CODE_CAVE[0]} B cave)'
    # no pointer word anywhere may reference the neutered handler bodies / caves
    for lo, hi in [CODE_CAVE] + CAVES:
        for a in range(lo, hi, 2):
            for w in (a, a | 1):
                assert stock.find(struct.pack('>I', w), 0x200) < 0 or a in (0xb1820, 0xb1830, 0xb1828), hex(a)
    fw[CODE_CAVE[0] - B:CODE_CAVE[0] - B + len(code)] = code
    # ---- data: option lists, label tables, strings
    caves = [list(c) for c in CAVES] + [[CODE_CAVE[0] + len(code), CODE_CAVE[1]]]
    def alloc(n, align):
        for c in caves:
            a = (c[0] + align - 1) & ~(align - 1)
            if a + n <= c[1]:
                c[0] = a + n
                return a
        sys.exit(f'caves full ({n} B, left {[(hex(a), b - a) for a, b in caves]})')
    names = [n for n in items8 if n not in LBL]
    la8 = alloc(4 * len(items8), 4)
    la7 = alloc(4 * len(items7), 4)
    lbl = dict(LBL)
    tabs = {n: alloc(36, 4) for n in names}
    for n in names:
        st = enc(n)              # (1,code) pairs + \0\0
        sa = alloc(len(st), 2); fw[sa - B:sa - B + len(st)] = st
        fw[tabs[n] - B:tabs[n] - B + 36] = struct.pack('>9I', *[sa] * 9)
        lbl[n] = tabs[n]
    for la, items in ((la8, items8), (la7, items7)):
        fw[la - B:la - B + 4 * len(items)] = struct.pack(f'>{len(items)}I', *[lbl[n] for n in items])
    syms['free'] = [(hex(a), b - a) for a, b in caves]
    # ---- patches
    P = []
    def put(a, data, expect=None):
        o = a - B
        if expect is not None: assert fw[o:o + len(expect)] == expect, f'{a:#x}: {fw[o:o+len(expect)].hex()} != {expect.hex()}'
        P.append((a, bytes(fw[o:o + len(data)]), data)); fw[o:o + len(data)] = data
    stub = struct.pack('>HHH', 0x2000, 0x43c0, 0x4770)          # movs r0,#0; mvns r0,r0; bx lr
    for a, exp in NEUTER: put(a, stub, bytes.fromhex(exp))
    for name, m in MENUS.items():
        S, la, n = (syms['S8'], la8, n8) if m['mf'] else (syms['S7'], la7, n7)
        put(m['row'] + 4, struct.pack('>I', la), struct.pack('>I', m['list']))
        put(m['row'] + 8, bytes([n]), bytes([m['n']]))
        for site, tgt in m['fills']:
            lit = (site + 8 + 3) & ~3
            assert lit + 4 <= tgt
            imm = (lit - ((site + 4) & ~3)) // 4
            put(site, struct.pack('>H', 0x4900 | imm) + bl(site + 2, syms['hook_load']) + b_uncond(site + 6, tgt),
                bl(site, FOCUS_GET))
            put(lit, struct.pack('>I', S))
        mlook, cbl, pool, smap = m['commit']
        put(mlook, struct.pack('>H', 0x46c0), bytes.fromhex('5c08'))          # ldrb r0,[r1,r0] -> nop (mov r8,r8)
        put(cbl, bl(cbl, syms['hook_commit']), bl(cbl, FOCUS_SET))
        put(pool, struct.pack('>I', S), struct.pack('>I', smap))
        site, var, exp = m['dd']
        put(site, bl(site, syms['hook_dd_v3' if var == 'v3' else 'hook_dd']), bytes.fromhex(exp))
    syms['optlist8'], syms['optlist7'] = la8, la7
    return bytes(fw), syms, P, dis, code


if __name__ == '__main__':
    if not os.path.exists(STOCK):
        sys.exit(f'missing {STOCK}\nextract Ricoh\'s updater first: see firmware/README.md')
    if sys.argv[1] == 'selftest':
        s = open(STOCK, 'rb').read()
        print('stock rebuild identical:', make_update(s[0x200:]) == s)
        sys.exit()
    v = sys.argv[1]
    fw, syms, P, dis, code = build(v)
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    out = os.path.join(HERE, 'out', f'LRFLECT3_{v}')
    open(out, 'wb').write(make_update(fw))
    open(os.path.join(HERE, 'out', f'fw_{v}.bin'), 'wb').write(fw)
    open(os.path.join(HERE, 'out', f'hooks_{v}.lst'), 'w').write(dis)
    print(f'variant {v}: {VARIANTS[v]}  code {len(code)} B  free {syms["free"]} ->', out)
    for k in ('hook_commit', 'hook_load', 'hook_dd', 'hook_dd_v3', 'S8', 'S7', 'orig', 'optlist8', 'optlist7'):
        print(f'  {k:12s} {syms[k]:#x}')
    for a, old, new in P: print(f'  patch {a:#x}: {old.hex()} -> {new.hex()}')
