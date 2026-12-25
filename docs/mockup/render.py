"""Render mockup GIFs of the patched FOCUS menu from the firmware's own draw calls (see fwdraw.py).

usage: python3 docs/mockup/render.py      (after snapmenu/build.py A)
Positions, sizes, strings and colour indices come from the real GX8 drawing code run in Unicorn.
Colours, font, frame lines and the bottom help bar are approximations of the real LCD (manual p.63/65).
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fwdraw

PAL = {1: (235, 235, 235), 2: (200, 200, 200), 3: (168, 168, 168), 4: (12, 12, 12), 5: (48, 48, 48), 7: (150, 150, 150),
       8: (28, 28, 28), 10: (60, 60, 60), 11: (250, 250, 250), 12: (96, 96, 96)}
W, H, SCALE = 360, 240, 2
FONT = next((f for f in ('/System/Library/Fonts/Supplemental/Arial Narrow.ttf', '/Library/Fonts/Arial Narrow.ttf',
                         '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf') if os.path.exists(f)), None)
font = ImageFont.truetype(FONT, 19) if FONT else ImageFont.load_default()
small = ImageFont.truetype(FONT, 14) if FONT else ImageFont.load_default()
sym = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', 15) \
    if os.path.exists('/System/Library/Fonts/Supplemental/Arial Unicode.ttf') else font


inf_font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', 20) \
    if os.path.exists('/System/Library/Fonts/Supplemental/Arial Unicode.ttf') else font


def icon(x, y):
    if (x, y) == (278, 55): return '▲'
    if (x, y) == (278, 195): return '▼'
    if x == 216: return '◄'
    return None


def paint(ops, dd_open, title):
    im = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    bgim = Image.new('RGB', (W, H), (0, 0, 0)); bd = ImageDraw.Draw(bgim)   # fills only, for text colour
    d.rectangle([16, 47, 339, 210], outline=PAL[1], width=1)          # frame line (drawn by 0x5c8b0, approximated)
    for o in ops:                                                       # painter's order = firmware call order
        if o[0] == 'fill':
            _, x, y, w, h, c = o
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=PAL.get(c, (255, 0, 255)))
            bd.rectangle([x, y, x + w - 1, y + h - 1], fill=PAL.get(c, (255, 0, 255)))
            continue
        _, x, y, s, raw, col = o
        if raw and raw[0][0] != 1:
            ic = icon(x, y)
            if ic and col != 5: d.text((x + 2, y - 1), ic, font=sym, fill=PAL[11])
            continue
        bg = bgim.getpixel((min(x + 4, W - 1), min(y + 10, H - 1)))
        fg = (25, 25, 25) if sum(bg) > 400 else (245, 245, 245)
        d.rectangle([x, y, x + int(d.textlength(s, font=font)) + 1, y + 19], fill=bg)   # text cell background
        if s == '∞':
            d.text((x, y - 7), s, font=inf_font, fill=fg)
        else:
            d.text((x, y - 1), s, font=font, fill=fg)
    help_ = 'MENU CANCEL' if dd_open else 'MENU EXIT'
    d.text((22, 216), help_, font=small, fill=(230, 230, 230))
    d.text((300, 216), 'OK ◄' if dd_open else 'OK ►', font=small, fill=(230, 230, 230))
    d.text((228, 22), title, font=small, fill=(200, 200, 200))
    return im.resize((W * SCALE, H * SCALE), Image.NEAREST)


def gif(name, fw, menu, title, script):
    scr = fwdraw.Screen(fw, menu)
    frames, durs = [], []
    for item, cursor, saved, ms in script:
        frames.append(paint(scr.frame(item, cursor, saved), saved is not None, title)); durs.append(ms)
    out = os.path.join(HERE, name)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
    print(out, len(frames), 'frames')


if __name__ == '__main__':
    fw = open(os.path.join(HERE, '..', '..', 'snapmenu', 'out', 'fw_A.bin'), 'rb').read()
    # (item, cursor, saved-or-None, ms). Normal / A/M list: 1 AF 2 MF 3 1M 4 1.5M 5 2M 6 2.5M 7 5M 8 inf
    walk = lambda saved, path: [(2, c, saved, 550) for c in path]
    gif('focus_normal.gif', fw, 'normal', 'STILL (green)',
        [(2, 6, None, 1400)] + walk(6, [6, 7, 8, 8, 7, 6, 5, 4, 3, 3]) + [(2, 3, None, 1800)])
    gif('focus_am.gif', fw, 'am', 'A/M',
        [(2, 1, None, 1400)] + walk(1, [1, 2, 3, 4, 5, 6, 7, 7]) + [(2, 7, None, 1800)])
    # scene list: 1 AF 2 1M 3 1.5M 4 2M 5 2.5M 6 5M 7 inf
    gif('focus_scene.gif', fw, 'scene', 'SCENE',
        [(2, 5, None, 1400)] + walk(5, [5, 6, 7, 7, 6, 5, 4, 3, 2, 2]) + [(2, 2, None, 1800)])
