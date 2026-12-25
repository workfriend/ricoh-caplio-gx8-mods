"""Generate every SD-card file into card/out/<folder>/ (one LRFLECT7 or LRFLECT3 per folder).
snapmod-* = GX8 snap-distance mod (firmware), ricoh-id-* = Sea&Sea DX-8000G -> Ricoh identity (settings flag only).

usage: python3 card/make_card.py        (after firmware/ is extracted and snapmenu/build.py A [B] has run)

Type-5 LRFLECT7 files = Ricoh's lrflect7 header + adjust-engine lines (tools/build_type5.py).
LRFLECT3 files = full main firmware (Ricoh 1.12 stock, or the snap-menu build).
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_type5 as t5

OUT = os.path.join(HERE, 'out')
FW = os.path.join(ROOT, 'firmware', 'gx8-112_extracted', 'Caplio GX8 Update', 'Firmware rel 1.12')
HEAD = ['X12C0', 'X12C0']
SET = lambda off, val: HEAD + ['UEEF1', f'V{off:04X}', f'W{val:04X}', 'UEE00']   # read-modify-write one word, commit

TYPE5 = {
    'ricoh-id-1-backup':        HEAD + ['UEE52'],        # settings/calibration block -> ADJROM.DAT (read only)
    'ricoh-id-2-swap':      SET(0xAC, 0),            # branding selector 1 (generic DSC / Sea&Sea) -> 0 (RICOH Caplio GX8)
    'ricoh-id-undo':     SET(0xAC, 1),            # back to the Sea&Sea / generic DSC identity
    'ricoh-id-restore-backup':  HEAD + ['UEE53'],        # write ADJROM.DAT from the card back to flash
    # extras: one fixed snap distance without the firmware mod (persists, but no menu)
    'extra-fixed-snap-1m':   SET(0x892, 0x0401),
    'extra-fixed-snap-1.5m': SET(0x892, 0x02AB),
    'extra-fixed-snap-2m':   SET(0x892, 0x0200),
    'extra-fixed-snap-5m':   SET(0x892, 0x00CD),
    'extra-fixed-snap-2.5m-stock': SET(0x892, 0x019A),
    'extra-dump-flash': HEAD + ['UEE5C'],       # whole firmware partition -> FPROM.DAT (read only, research)
}
FIRMWARE = {
    'snapmod-install': os.path.join(ROOT, 'snapmenu', 'out', 'LRFLECT3_A'),
    'extra-snapmod-alt-order':   os.path.join(ROOT, 'snapmenu', 'out', 'LRFLECT3_B'),
    'snapmod-uninstall':   os.path.join(FW, 'lrflect3'),
}

if __name__ == '__main__':
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    for name, lines in TYPE5.items():
        data = t5.build(lines)
        assert not t5.check(data), (name, t5.check(data))
        os.makedirs(os.path.join(OUT, name))
        open(os.path.join(OUT, name, 'LRFLECT7'), 'wb').write(data)
        print(f'{name:36s} LRFLECT7  {" ".join(lines)}')
    for name, src in FIRMWARE.items():
        if not os.path.exists(src):
            print(f'{name:36s} SKIPPED (missing {os.path.relpath(src, ROOT)}; run snapmenu/build.py first)')
            continue
        os.makedirs(os.path.join(OUT, name))
        shutil.copyfile(src, os.path.join(OUT, name, 'LRFLECT3'))
        print(f'{name:36s} LRFLECT3  {os.path.relpath(src, ROOT)}')
