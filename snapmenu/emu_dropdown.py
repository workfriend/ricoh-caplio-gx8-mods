"""Run the GX8 drop-down drawer 0x1135b0 in Unicorn for the FOCUS item (variant 0, item 2) and record
every rectangle / text it draws. Checks: nothing below the 240-line OSD plane (fill 0xc2950 does not clip),
the visible labels form a window containing the cursor entry, and the saved-value marker is inside the list box.

usage: emu_dropdown.py [fw.bin ...]   (default: stock + out/fw_A.bin + out/fw_B.bin)
"""
import struct, sys
from unicorn import *
from unicorn.arm_const import *

B = 0x1c000
STATE = 0x21146c
# descriptor -> rows (desc+4 variant is static data: 0 normal, 6 A/M, 3 scene)
MENUS = {'normal': (0x17d2a0, 0x17d0fc), 'am': (0x17dd08, 0x17dbe8), 'scene': (0x17d864, 0x17d7b0)}
DESC, ROWS = MENUS['normal']
RET = 0x3fff00
H = 240                     # OSD plane = 0xa8c0 B = 180 B/line x 240 lines (0xc223c)

def r32(mu, a): return struct.unpack('>I', mu.mem_read(a, 4))[0]
def r16(mu, a): return struct.unpack('>H', mu.mem_read(a, 2))[0]

def draw(fw, saved, cursor, menu='normal', item=2):
    DESC, ROWS = MENUS[menu]; FOCUS_ROW = ROWS + 12 * (item - 1)
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_BIG_ENDIAN)
    mu.mem_map(0, 0x400000); mu.mem_write(B, fw)
    mu.mem_map(0x08000000, 0x40000)
    mu.mem_write(DESC + 7, bytes([item])); mu.mem_write(DESC + 8, bytes([saved]))
    mu.mem_write(STATE + 8, struct.pack('>I', saved))   # 0x11269e: [state+8] = desc+8 at open
    mu.mem_write(FOCUS_ROW + 9, bytes([cursor]))
    ops = []
    def stub(name):
        def f(mu, addr, size, ud):
            r1 = mu.reg_read(UC_ARM_REG_R1)
            if name == 'fill':
                x, y, w, h = struct.unpack('>4H', mu.mem_read(r1, 8)); ops.append(('fill', x, y, w, h, mu.reg_read(UC_ARM_REG_R2)))
            elif name == 'text':
                x, y = struct.unpack('>2H', mu.mem_read(r1, 4)); ops.append(('text', x, y, r32(mu, r1 + 8)))
            elif name == 'region':
                x, y, w, h = struct.unpack('>4H', mu.mem_read(r1, 8)); ops.append(('region', x, y, w, h))
            elif name == 'lang':
                mu.reg_write(UC_ARM_REG_R0, 0)
            mu.reg_write(UC_ARM_REG_PC, mu.reg_read(UC_ARM_REG_LR) | 1)
        return f
    for a, n in ((0x5c922, 'fill'), (0x5c99e, 'text'), (0x5caac, 'region'), (0x112a3c, 'other'), (0x1087c0, 'lang')):
        mu.hook_add(UC_HOOK_CODE, stub(n), begin=a, end=a)
    mu.reg_write(UC_ARM_REG_SP, 0x3f0000); mu.reg_write(UC_ARM_REG_LR, RET | 1)
    mu.reg_write(UC_ARM_REG_R0, 1); mu.reg_write(UC_ARM_REG_R1, DESC)
    try: mu.emu_start(0x1135b0 | 1, RET, count=20000)
    except UcError as ex: ops.append(('ERR', str(ex)))
    return ops

def labels(fw, menu='normal'):
    FOCUS_ROW = MENUS[menu][1] + 12
    def w(a): return struct.unpack('>I', fw[a - B:a - B + 4])[0]
    lst, n = w(FOCUS_ROW + 4), fw[FOCUS_ROW + 8 - B]
    names = {}
    for i in range(n):
        s = w(w(lst + 4 * i))               # label table -> language 0 string
        names[s] = i + 1
    return n, names

def check(path, menu='normal'):
    fw = open(path, 'rb').read()
    n, names = labels(fw, menu)
    bad = 0
    print(f'=== {path} [{menu}]: FOCUS has {n} entries')
    for saved in range(1, n + 1):
        for cursor in range(1, n + 1):
            ops = draw(fw, saved, cursor, menu)
            over = [o for o in ops if o[0] in ('fill', 'region') and o[2] + o[4] > H]
            vis = [names.get(o[3]) for o in ops if o[0] == 'text' and o[3] in names]
            win_ok = cursor in vis and vis == list(range(vis[0], vis[0] + len(vis))) if vis else False
            marker = [o for o in ops if o[0] == 'fill' and o[3] == 8]
            mk_ok = all(69 <= o[2] and o[2] + o[4] <= 69 + 130 for o in marker)
            ok = not over and win_ok and mk_ok
            bad += not ok
            if not ok or (saved == cursor):
                print(f'  saved {saved} cursor {cursor}: visible {vis} marker y {[o[2] for o in marker]}'
                      f'{"  OVERFLOW " + str([(o[0], o[2], o[2] + o[4]) for o in over]) if over else ""}'
                      f'{"" if win_ok else "  CURSOR NOT VISIBLE"}{"" if mk_ok else "  MARKER OUTSIDE BOX"}  {"OK" if ok else "FAIL"}')
    print(f'  -> {n * n - bad}/{n * n} OK')
    return bad == 0

if __name__ == '__main__':
    import os, tempfile
    paths = sys.argv[1:]
    if not paths:
        here = os.path.dirname(os.path.abspath(__file__))
        stock = os.path.join(here, '..', 'firmware', 'gx8-112_extracted', 'Caplio GX8 Update', 'Firmware rel 1.12', 'lrflect3')
        sp = os.path.join(tempfile.gettempdir(), 'gx8_stock_payload.bin')
        open(sp, 'wb').write(open(stock, 'rb').read()[0x200:])
        paths = [sp] + [os.path.join(here, 'out', f'fw_{v}.bin') for v in 'AB']
    res = [check(p, m) for p in paths for m in MENUS]
    print('ALL OK' if all(res) else 'FAILURES')
