"""Build the end-user release.

usage: python3 release/make_release.py VERSION     (after snapmenu/build.py A)

1. Embeds the snap-mod patch (this project's bytes only: diff of snapmenu/out/LRFLECT3_A against Ricoh's lrflect3)
   and its expected sha256 into release/gx8tool.py.
2. Runs gx8tool.py --all to make the SD-card files, and checks them against card/make_card.py's output.
3. Writes dist/dx8000g-gx8-VERSION.zip: QUICKSTART.txt, gx8tool.py and LICENSE only. Ricoh's updater and anything built from
   it (the card files) are NOT included: users supply gx8-112.exe and gx8tool.py builds the files from it.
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

    name = f'ricoh-caplio-gx8-mods-{version}'
    dist = os.path.join(ROOT, 'dist', name)
    if os.path.isdir(dist): shutil.rmtree(dist)
    os.makedirs(dist)
    shutil.copy(TOOL, dist); shutil.copy(os.path.join(HERE, 'QUICKSTART.txt'), dist)
    shutil.copy(os.path.join(ROOT, 'LICENSE'), dist)
    # test run: build the card files from the local updater, compare, then leave them out of the zip
    test = os.path.join(ROOT, 'dist', 'selftest-card-files')
    if os.path.isdir(test): shutil.rmtree(test)
    subprocess.run([sys.executable, '-I', os.path.join(dist, 'gx8tool.py'), '--exe', os.path.join(FW, 'gx8-112.exe'),
                    '--all', test], check=True)
    # cross-check against the developer build (card/make_card.py)
    ref = {}   # tool step names == card/make_card.py folder names
    for step in os.listdir(test):
        for f in os.listdir(os.path.join(test, step)):
            a = open(os.path.join(test, step, f), 'rb').read()
            b = open(os.path.join(ROOT, 'card', 'out', ref.get(step, step), f), 'rb').read()
            assert a == b, f'{step}/{f} differs from card/make_card.py output'
    zp = os.path.join(ROOT, 'dist', name + '.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(dist):
            for f in sorted(fs):
                p = os.path.join(d, f); z.write(p, os.path.join(name, os.path.relpath(p, dist)))
    shutil.rmtree(test)
    print(zp, os.path.getsize(zp), 'bytes (tool + quick start only); test build identical to card/make_card.py')


if __name__ == '__main__':
    main(sys.argv[1])
