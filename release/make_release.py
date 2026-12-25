"""Build the end-user release.

usage: python3 release/make_release.py VERSION     (after snapmenu/build.py A)

1. Embeds the snap-mod patch (this project's bytes only: diff of snapmenu/out/LRFLECT3_A against Ricoh's lrflect3)
   and its expected sha256 into release/gx8tool.py.
2. Runs gx8tool.py --all to make the SD-card files, and checks them against card/make_card.py's output.
3. Writes dist/dx8000g-gx8-VERSION.zip: QUICKSTART.txt, SD-CARD-FILES/, gx8tool.py, gx8-112.exe.
"""
import base64, hashlib, os, re, shutil, struct, subprocess, sys, zipfile, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
FW = os.path.join(ROOT, 'firmware')
STOCK = os.path.join(FW, 'gx8-112_extracted', 'Caplio GX8 Update', 'Firmware rel 1.12', 'lrflect3')
MOD = os.path.join(ROOT, 'snapmenu', 'out', 'LRFLECT3_A')
TOOL = os.path.join(HERE, 'gx8tool.py')


def patch_blob(stock, mod):
    p0, p1, out, i = stock[0x200:], mod[0x200:], b'', 0
    while i < len(p0):
        if p0[i] != p1[i]:
            j = i
            while j < len(p0) and any(p0[k] != p1[k] for k in range(j, min(j + 8, len(p0)))): j += 1
            out += struct.pack('>IH', i, j - i) + p1[i:j]; i = j
        else:
            i += 1
    return base64.b64encode(zlib.compress(out, 9)).decode()


def main(version):
    stock, mod = open(STOCK, 'rb').read(), open(MOD, 'rb').read()
    s = open(TOOL).read()
    s = re.sub(r"^MOD_SHA = '[^']*'", f"MOD_SHA = '{hashlib.sha256(mod).hexdigest()}'", s, flags=re.M)
    s = re.sub(r"^PATCH = '[^']*'", f"PATCH = '{patch_blob(stock, mod)}'", s, flags=re.M)
    open(TOOL, 'w').write(s)

    name = f'dx8000g-gx8-{version}'
    dist = os.path.join(ROOT, 'dist', name)
    if os.path.isdir(dist): shutil.rmtree(dist)
    os.makedirs(dist)
    shutil.copy(TOOL, dist); shutil.copy(os.path.join(FW, 'gx8-112.exe'), dist)
    shutil.copy(os.path.join(HERE, 'QUICKSTART.txt'), dist)
    subprocess.run([sys.executable, '-I', os.path.join(dist, 'gx8tool.py'), '--all', os.path.join(dist, 'SD-CARD-FILES')], check=True)
    # cross-check against the developer build (card/make_card.py)
    ref = {'part2-fw-snapmenu': 'part2-fw-snapmenu-A'}
    for step in os.listdir(os.path.join(dist, 'SD-CARD-FILES')):
        for f in os.listdir(os.path.join(dist, 'SD-CARD-FILES', step)):
            a = open(os.path.join(dist, 'SD-CARD-FILES', step, f), 'rb').read()
            b = open(os.path.join(ROOT, 'card', 'out', ref.get(step, step), f), 'rb').read()
            assert a == b, f'{step}/{f} differs from card/make_card.py output'
    zp = os.path.join(ROOT, 'dist', name + '.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(dist):
            for f in sorted(fs):
                p = os.path.join(d, f); z.write(p, os.path.join(name, os.path.relpath(p, dist)))
    print(zp, os.path.getsize(zp), 'bytes; all card files identical to card/make_card.py')


if __name__ == '__main__':
    main(sys.argv[1])
