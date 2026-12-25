"""Run the patched GX8 FOCUS commit / fill paths in Unicorn for every cursor of every patched menu.

usage: emu_test.py [A B ...]   (default A B; reads out/fw_<v>.bin and out/hooks_<v>.lst)
"""
import os, re, struct, sys
from unicorn import *
from unicorn.arm_const import *
B = 0x1c000
STORE = 0x08010000
R = {'r4': UC_ARM_REG_R4, 'r5': UC_ARM_REG_R5, 'r6': UC_ARM_REG_R6}
# menu: rows base, commit (start at 'ldrb r0,[rX,#21]', end after bl, reg), fills (start, end after strb, reg)
MENUS = {
    'normal': dict(rows=0x17d0fc, commit=(0x4f3dc, 0x4f3e6, 'r6'), fills=[(0x4eeaa, 0x4eecc, 'r4'), (0x4f19a, 0x4f1bc, 'r5')], mf=True),
    'am':     dict(rows=0x17dbe8, commit=(0x50e88, 0x50e92, 'r5'), fills=[(0x50a52, 0x50a74, 'r4')], mf=True),
    'scene':  dict(rows=0x17d7b0, commit=(0x50308, 0x50312, 'r5'), fills=[(0x500aa, 0x500c0, 'r5')], mf=False),
}

def run(fw, start, end, regs, setup):
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_BIG_ENDIAN)
    mu.mem_map(0, 0x400000); mu.mem_write(B, fw)
    mu.mem_map(0x08000000, 0x40000)
    mu.mem_write(STORE + 0x892, struct.pack('>HH', 410, 0))   # ROM default SNAP / inf (= this unit's dump)
    setup(mu)
    mu.reg_write(UC_ARM_REG_SP, 0x3f0000)
    for r, v in regs.items(): mu.reg_write(R[r], v)
    mu.emu_start(start | 1, end, count=5000)
    return mu

def rd8(mu, a): return mu.mem_read(a, 1)[0]
def rd16(mu, a): return struct.unpack('>H', mu.mem_read(a, 2))[0]

def test(v):
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
    fw = open(f'{out}/fw_{v}.bin', 'rb').read()
    ORIG = int(re.search(r'^([0-9a-f]+) <orig>:', open(f'{out}/hooks_{v}.lst').read(), re.M).group(1), 16)
    ok = True
    for name, m in MENUS.items():
        row = m['rows'] + 12
        n = fw[row + 8 - B]
        print(f'--- variant {v} / {name}: {n} entries')
        for cur in range(1, n + 1):
            cad = m['rows'] + 21
            s0, e0, r0 = m['commit']
            mu = run(fw, s0, e0, {r0: m['rows']}, lambda mu: mu.mem_write(cad, bytes([cur])))
            mode, word, orig = rd8(mu, 0x1b058), rd16(mu, STORE + 0x892), rd16(mu, ORIG)
            snap = bytes(mu.mem_read(STORE + 0x890, 8)); setv = bytes(mu.mem_read(0x1b050, 16)); ov = bytes(mu.mem_read(ORIG, 2))
            def setup2(m2):
                m2.mem_write(STORE + 0x890, snap); m2.mem_write(0x1b050, setv); m2.mem_write(ORIG, ov)
                m2.mem_write(cad, b'\x00')
            back = [rd8(run(fw, s, e, {r: m['rows']}, setup2), cad) for s, e, r in m['fills']]
            good = all(b == cur for b in back) and (m['mf'] or mode != 1)
            ok &= good
            dist = f'{1024/word:.2f} m' if word else 'inf'
            print(f'  cursor {cur} -> mode {mode} word {word:5d} ({dist:7s}) reopen -> {back} {"OK" if good else "FAIL"}')
    return ok

vs = sys.argv[1:] or ['A', 'B']
r = all([test(v) for v in vs])
print('ALL OK' if r else 'FAILURES')
