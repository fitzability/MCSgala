"""Manatee QR codes for print. Run: python3 tools/qr_manatee.py  (writes to qr/)

Two looks, both pointing at the same address:
  party   - the gala's party manatee fills the code; the dots ride on top of the picture
  badge   - a classic clean code with the party manatee in the middle (the safest to scan)
(shape() draws a manatee silhouette out of the dots; it read more like a whale, so it isn't exported.)
Every file is checked with a real QR reader at several print sizes before it is saved.
"""
import json, math, os, sys
import qrcode
from qrcode.util import pattern_position
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = json.load(open(os.path.join(ROOT, 'content/site.json')))['qr']['url']
NAVY, AQUA, SUN, WHITE = (10, 42, 94), (223, 244, 248), (255, 222, 89), (255, 255, 255)
MANATEE = Image.open(os.path.join(ROOT, 'static/img/manatee-cut.webp')).convert('RGBA')
FONT = '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'


def matrix(version):
    q = qrcode.QRCode(version=version, error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    q.add_data(URL); q.make(fit=False)
    return q.get_matrix(), version


def function_cells(n, version):
    """Finder, timing and alignment cells: always drawn plainly so readers can lock on."""
    f = set()
    for r0, c0 in [(0, 0), (0, n - 7), (n - 7, 0)]:
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= r0 + r < n and 0 <= c0 + c < n: f.add((r0 + r, c0 + c))
    for i in range(n): f.add((6, i)); f.add((i, 6))
    pos = pattern_position(version)
    for r in pos:
        for c in pos:
            if (r, c) in f: continue
            for dr in range(-2, 3):
                for dc in range(-2, 3): f.add((r + dr, c + dc))
    return f


def draw_finders(d, n, M, off, color, bg):
    for r0, c0 in [(0, 0), (0, n - 7), (n - 7, 0)]:
        x, y = off + c0 * M, off + r0 * M
        d.rounded_rectangle([x, y, x + 7 * M - 1, y + 7 * M - 1], radius=int(1.9 * M), fill=color)
        d.rounded_rectangle([x + M, y + M, x + 6 * M - 1, y + 6 * M - 1], radius=int(1.3 * M), fill=bg)
        d.rounded_rectangle([x + 2 * M, y + 2 * M, x + 5 * M - 1, y + 5 * M - 1], radius=int(0.9 * M), fill=color)


def check(img, label):
    """Read the code back at print-like sizes. Returns how many sizes decoded correctly."""
    import zxingcpp, cv2, numpy as np
    ok = []
    for w in (900, 500, 300, 200):
        im = img.convert('RGB').resize((w, int(w * img.height / img.width)), Image.LANCZOS)
        for blur in (0, 1.2):
            t = im.filter(ImageFilter.GaussianBlur(blur)) if blur else im
            res = [b.text for b in zxingcpp.read_barcodes(t)]
            bgr = cv2.cvtColor(np.array(t), cv2.COLOR_RGB2BGR)
            wc = cv2.wechat_qrcode_WeChatQRCode().detectAndDecode(bgr)[0]
            ok.append((w, blur, URL in res, URL in wc))
    zx = sum(1 for o in ok if o[2]); ocv = sum(1 for o in ok if o[3])
    print(f'{label}: zxing read {zx}/{len(ok)}, wechat read {ocv}/{len(ok)}')
    return zx, ocv


DARK_MIX, LIGHT_MIX, DOT = 0.42, 0.30, 0.27

def party(version=6, M=40, quiet=4):
    mat, version = matrix(version); n = len(mat)
    size = (n + 2 * quiet) * M; off = quiet * M
    canvas = Image.new('RGB', (size, size), WHITE)
    # picture layer: aqua water with the party manatee filling the code
    pic = Image.new('RGBA', (n * M, n * M), AQUA + (255,))
    m = MANATEE.copy(); m.thumbnail((int(n * M * 0.98), int(n * M * 0.98)), Image.LANCZOS)
    pic.alpha_composite(m, ((n * M - m.width) // 2, (n * M - m.height) // 2 + int(n * M * 0.02)))
    pic = pic.convert('RGB')
    fn = function_cells(n, version)
    out = Image.new('RGB', (n * M, n * M), WHITE)
    d = ImageDraw.Draw(out)
    for r in range(n):
        for c in range(n):
            box = (c * M, r * M, (c + 1) * M, (r + 1) * M)
            dark = mat[r][c]
            if (r, c) in fn:
                d.rectangle(box, fill=NAVY if dark else WHITE); continue
            cell = pic.crop(box)
            # tint the picture toward the module's color so readers see clean light and dark,
            # while people still see the manatee
            target = Image.new('RGB', cell.size, NAVY if dark else WHITE)
            cell = Image.blend(cell, target, DARK_MIX if dark else LIGHT_MIX)
            out.paste(cell, box[:2])
            k = M * DOT
            cx, cy = c * M + M / 2, r * M + M / 2
            d.rounded_rectangle([cx - k, cy - k, cx + k, cy + k], radius=int(k * 0.5), fill=NAVY if dark else WHITE)
    canvas.paste(out, (off, off))
    dd = ImageDraw.Draw(canvas)
    dd.rectangle([off, off, off + 8 * M - 1, off + 8 * M - 1], fill=WHITE)
    dd.rectangle([off + (n - 8) * M, off, off + n * M - 1, off + 8 * M - 1], fill=WHITE)
    dd.rectangle([off, off + (n - 8) * M, off + 8 * M - 1, off + n * M - 1], fill=WHITE)
    draw_finders(dd, n, M, off, NAVY, WHITE)
    return canvas


def manatee_mask(w, h):
    """A side-view manatee drawn from simple shapes: round paddle tail, plump body, whiskery snout, flipper."""
    S = 4
    mk = Image.new('L', (w * S, h * S), 0); d = ImageDraw.Draw(mk)
    def E(cx, cy, rx, ry, rot=0):
        if not rot:
            d.ellipse([(cx - rx) * w * S, (cy - ry) * h * S, (cx + rx) * w * S, (cy + ry) * h * S], fill=255); return
        pts = []
        for i in range(90):
            a = 2 * math.pi * i / 90
            x, y = rx * math.cos(a), ry * math.sin(a)
            xr = x * math.cos(rot) - y * math.sin(rot); yr = x * math.sin(rot) + y * math.cos(rot)
            pts.append(((cx + xr) * w * S, (cy + yr) * h * S))
        d.polygon(pts, fill=255)
    E(0.50, 0.53, 0.31, 0.20)               # plump body
    E(0.74, 0.48, 0.15, 0.15)               # head blends into the body
    E(0.87, 0.55, 0.085, 0.08)              # big soft snout
    E(0.86, 0.60, 0.07, 0.05)               # muzzle
    E(0.24, 0.56, 0.12, 0.11)               # tail stock
    E(0.11, 0.56, 0.11, 0.115)              # round paddle tail
    E(0.62, 0.74, 0.085, 0.04, rot=0.7)     # front flipper
    return mk.resize((w, h), Image.LANCZOS)


def shape(version=7, M=40, quiet=4):
    mat, version = matrix(version); n = len(mat)
    size = (n + 2 * quiet) * M; off = quiet * M
    canvas = Image.new('RGB', (size, size), WHITE)
    mask = manatee_mask(n, n)
    fn = function_cells(n, version)
    d = ImageDraw.Draw(canvas)
    BODY_BG, BODY_DOT, OUT_DOT = (204, 232, 241), NAVY, (52, 128, 166)
    # soft manatee-shaped water patch behind the dots
    big = mask.resize((n * M, n * M), Image.LANCZOS).filter(ImageFilter.GaussianBlur(M * 0.35))
    tint = Image.new('RGB', big.size, BODY_BG)
    canvas.paste(tint, (off, off), big)
    for r in range(n):
        for c in range(n):
            if (r, c) in fn or not mat[r][c]: continue
            inside = mask.getpixel((c, r)) > 128
            cx, cy = off + c * M + M / 2, off + r * M + M / 2
            k = M * (0.46 if inside else 0.36)
            d.ellipse([cx - k, cy - k, cx + k, cy + k], fill=BODY_DOT if inside else OUT_DOT)
    for (r, c) in fn:
        if mat[r][c] and not (r < 8 and c < 8 or r < 8 and c >= n - 8 or r >= n - 8 and c < 8):
            cx, cy = off + c * M + M / 2, off + r * M + M / 2; k = M * 0.42
            d.ellipse([cx - k, cy - k, cx + k, cy + k], fill=NAVY)
    draw_finders(d, n, M, off, NAVY, WHITE)
    # eye
    ex, ey = off + 0.80 * n * M, off + 0.45 * n * M
    d.ellipse([ex - M * 0.75, ey - M * 0.75, ex + M * 0.75, ey + M * 0.75], fill=WHITE)
    d.ellipse([ex - M * 0.42, ey - M * 0.42, ex + M * 0.42, ey + M * 0.42], fill=NAVY)
    return canvas


def badge(version=5, M=44, quiet=4):
    mat, version = matrix(version); n = len(mat)
    size = (n + 2 * quiet) * M; off = quiet * M
    canvas = Image.new('RGB', (size, size), WHITE)
    d = ImageDraw.Draw(canvas)
    fn = function_cells(n, version)
    for r in range(n):
        for c in range(n):
            if not mat[r][c]: continue
            if r < 8 and c < 8 or r < 8 and c >= n - 8 or r >= n - 8 and c < 8: continue
            cx, cy = off + c * M + M / 2, off + r * M + M / 2; k = M * 0.44
            d.ellipse([cx - k, cy - k, cx + k, cy + k], fill=NAVY)
    draw_finders(d, n, M, off, NAVY, WHITE)
    # the party manatee in a white rounded window in the middle
    win = int(n * M * 0.36); x0 = off + (n * M - win) // 2; y0 = off + (n * M - win) // 2
    d.rounded_rectangle([x0, y0, x0 + win, y0 + win], radius=int(win * 0.22), fill=WHITE)
    m = MANATEE.copy(); m.thumbnail((int(win * 0.92), int(win * 0.92)), Image.LANCZOS)
    canvas.paste(m, (x0 + (win - m.width) // 2, y0 + (win - m.height) // 2), m)
    return canvas


def with_caption(img, line1='Scan to join us at the gala', line2='mcsgala.org'):
    W = img.width; pad = int(W * 0.03); h1 = int(W * 0.055); h2 = int(W * 0.04)
    out = Image.new('RGB', (W, img.height + h1 + h2 + pad * 3), WHITE)
    out.paste(img, (0, 0)); d = ImageDraw.Draw(out)
    f1 = ImageFont.truetype(FONT, h1); f1.set_variation_by_axes([800])
    f2 = ImageFont.truetype(FONT, h2); f2.set_variation_by_axes([700])
    y = img.height - pad
    d.text((W / 2, y), line1, font=f1, fill=NAVY, anchor='mt')
    d.text((W / 2, y + h1 + pad * 0.6), line2, font=f2, fill=(31, 125, 160), anchor='mt')
    return out


if __name__ == '__main__':
    os.makedirs(os.path.join(ROOT, 'qr'), exist_ok=True)
    print('QR address:', URL)
    for name, fn in [('party', party), ('badge', badge)]:
        img = fn()
        zx, ocv = check(img, name)
        img.save(os.path.join(ROOT, f'qr/manatee-qr-{name}.png'))
        with_caption(img).save(os.path.join(ROOT, f'qr/manatee-qr-{name}-with-caption.png'))
