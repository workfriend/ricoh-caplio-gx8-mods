"""Check an ADJROM.DAT backup (from card/1-backup) and print the words the snap/identity files touch.
usage: check_adjrom.py ADJROM.DAT"""
import struct, sys
d = open(sys.argv[1], 'rb').read()
w = lambda o: struct.unpack('>H', d[o:o+2])[0]
ok = len(d) == 8192 and d[0] in (0xAA, 0x55)
print(f'size {len(d)} byte0 {d[0]:#04x} ->', 'OK' if ok else 'BAD BACKUP, do not run any write file')
print(f'+0x0ac branding selector {w(0xac)}   (1 = DSC/Sea&Sea, 0 = Ricoh)')
print(f'+0x892 SNAP word        {w(0x892)} (410 = 2.5 m)  -> {1024/w(0x892):.2f} m' if w(0x892) else '+0x892 SNAP word 0')
print(f'+0x894 infinity word    {w(0x894)} (0 expected)')
s, i = w(0x892), w(0x894)
if (s, i) != (410, 0):
    print('NOT the ROM defaults: rebuild snap files from these values:')
    for dist in (1, 1.5, 2, 2.5, 5): print(f'  {dist} m -> W{round(i + (s - i) * 2.5 / dist):04X}')
