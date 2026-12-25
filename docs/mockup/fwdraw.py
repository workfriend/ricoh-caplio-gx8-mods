"""Run the GX8 menu drawing code in Unicorn and record its draw calls (fills, texts) with real coordinates."""
import os, struct
from unicorn import *
from unicorn.arm_const import *

B = 0x1c000
STATE, RET = 0x21146c, 0x3fff00
MENUS = {'normal': (0x17d2a0, 0x17d0fc), 'am': (0x17dd08, 0x17dbe8), 'scene': (0x17d864, 0x17d7b0)}
# Ricoh menu font page 1: printable characters from code 0x02 in this order
P1 = {0x02 + i: ch for i, ch in enumerate(" !&'()+-./0123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
P1.update({0x31: '*', 0x3B: '∞'})


def decode(mu, ptr):
    out, raw = '', []
    for i in range(64):
        a, b = mu.mem_read(ptr + 2 * i, 2)
        if a == 0: break                       # prefix 0 ends the string
        raw.append((a, b))
        out += P1.get(b, '?') if a == 1 else '\x00'
    return out, raw


class Screen:
    def __init__(self, fw, menu='normal'):
        self.fw, (self.desc, self.rows) = fw, MENUS[menu]
        self.mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_BIG_ENDIAN)
        self.mu.mem_map(0, 0x400000); self.mu.mem_write(B, fw); self.mu.mem_map(0x08000000, 0x40000)
        self.ops = []
        for a, n in ((0x5c922, 'fill'), (0x5c99e, 'text'), (0x5caac, 'region'), (0x1087c0, 'lang'), (0x112a3c, 'x'),
                     (0x5c8b0, 'lines'), (0xdeaa4, 'x'), (0xdf160, 'x'), (0x10881c, 'x'), (0x10883c, 'x'), (0x6a508, 'x'), (0xb82fc, 'x')):
            self.mu.hook_add(UC_HOOK_CODE, self._stub(n), begin=a, end=a)

    def _stub(self, n):
        def f(mu, addr, size, ud):
            r1 = mu.reg_read(UC_ARM_REG_R1)
            if n == 'fill':
                self.ops.append(('fill',) + struct.unpack('>4H', mu.mem_read(r1, 8)) + (mu.reg_read(UC_ARM_REG_R2),))
            elif n == 'text':
                x, y = struct.unpack('>2H', mu.mem_read(r1, 4))
                s, raw = decode(mu, struct.unpack('>I', mu.mem_read(r1 + 8, 4))[0])
                col = struct.unpack('>H', mu.mem_read(r1 + 12, 2))[0]   # colour index (5 = background: hidden)
                self.ops.append(('text', x, y, s, raw, col))
            elif n == 'lang':
                mu.reg_write(UC_ARM_REG_R0, 1)      # language 1 = English (0 = Japanese)
            mu.reg_write(UC_ARM_REG_PC, mu.reg_read(UC_ARM_REG_LR) | 1)
        return f

    def call(self, fn, r0=1, r1=None, r2=0):
        mu = self.mu
        mu.reg_write(UC_ARM_REG_SP, 0x3f0000); mu.reg_write(UC_ARM_REG_LR, RET | 1)
        mu.reg_write(UC_ARM_REG_R0, r0); mu.reg_write(UC_ARM_REG_R1, self.desc if r1 is None else r1); mu.reg_write(UC_ARM_REG_R2, r2)
        mu.emu_start(fn | 1, RET, count=300000)

    def frame(self, item, cursor, saved=None):
        """item = selected menu row (1-based), cursor = value index of that row; saved != None -> drop-down open."""
        self.ops = []
        mu = self.mu
        mu.mem_write(self.desc + 6, bytes([0]))        # 0 = cursor in the rows (1 = on the tab bar)
        mu.mem_write(self.desc + 7, bytes([item])); mu.mem_write(self.desc + 8, bytes([0]))
        mu.mem_write(self.rows + 12 * (item - 1) + 9, bytes([cursor]))
        self.call(0x1125a4, r2=1)                      # whole menu screen
        if saved is not None:
            mu.mem_write(self.desc + 8, bytes([saved])); mu.mem_write(STATE + 8, struct.pack('>I', saved))
        self.call(0x11312e, r2=1)                      # rows with the selected-row highlight
        if saved is not None:
            self.call(0x1135b0)                        # drop-down
        return list(self.ops)
