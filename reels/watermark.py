"""Stamp an account's watermark on a finished Reel (or its cover), per brand file.

  python reels/watermark.py <input.mp4|.jpg> reels/brands/<account>.json <output>

Brand file = the account profile (reels/brands/<account>.json). Reads `handle` and the `watermark` block
(older flat files with these keys at the top level still work): logo (optional PNG path, relative to the brand file; drawn as a circle),
position (center | top-center | top-right | top-left | bottom-center; default center), opacity 0–1, size (px of the handle text),
color ('auto' picks dark or light ink from the picture behind it, or a hex colour), shadow.
Positions keep clear of Instagram's Reels UI: the top 12 % (header), the right column of buttons
(55–90 % of the height) and the bottom 22 % (caption). Video audio is copied untouched."""
import sys, os, json, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'fonts', 'CormorantGaramond-Italic-VF.ttf')

def probe_size(path):
    if path.lower().endswith(('.jpg', '.jpeg', '.png')):
        return Image.open(path).size
    out = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path]).decode().strip()
    w, h = out.split(','); return int(w), int(h)

def make_mark(brand, W, H, base, bg=None):
    s = brand.get('size', 40) * W / 1080
    font = ImageFont.truetype(FONT, int(s))
    try: font.set_variation_by_axes([600])
    except Exception: pass
    text = brand['handle']
    logo = None
    if brand.get('logo'):
        lp = brand['logo'] if os.path.isabs(brand['logo']) else os.path.join(base, brand['logo'])
        d = int(s * 1.6); lg = Image.open(lp).convert('RGBA').resize((d, d), Image.LANCZOS)
        m = Image.new('L', (d, d), 0); ImageDraw.Draw(m).ellipse((0, 0, d - 1, d - 1), fill=255)
        lg.putalpha(Image.composite(lg.split()[3], m, m)); logo = lg
    tb = font.getbbox(text); tw, th = tb[2] - tb[0], tb[3] - tb[1]
    gap = int(s * .4); lw = logo.size[0] + gap if logo else 0
    bw, bh = int(lw + tw + s), int(max(th, logo.size[1] if logo else 0) + s)
    im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    x0, cy = int(s / 2), bh // 2
    if logo: im.alpha_composite(logo, (x0, cy - logo.size[1] // 2))
    col = brand.get('color', 'auto')
    light = bg is None or bg > 140
    if col == 'auto': col = '#2A211A' if light else '#F6EEDC'
    shade = (255, 248, 235, 150) if light else (0, 0, 0, 170)
    if brand.get('shadow', True):
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((x0 + lw, cy - th // 2 - tb[1]), text, font=font, fill=shade)
        im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s * .12)), im); dr = ImageDraw.Draw(im)
    dr.text((x0 + lw, cy - th // 2 - tb[1]), text, font=font, fill=col)
    a = float(brand.get('opacity', .7)); im.putalpha(im.split()[3].point(lambda v: int(v * a)))
    pos = brand.get('position', 'center'); mx = int(W * .035)
    if pos == 'center': xy = ((W - bw) // 2, (H - bh) // 2)
    elif pos == 'top-center': xy = ((W - bw) // 2, int(H * .13))
    elif pos == 'top-left': xy = (mx, int(H * .13))
    elif pos == 'bottom-center': xy = ((W - bw) // 2, int(H * .74))
    else: xy = (W - bw - mx, int(H * .13))
    return im, xy

def load_brand(bf):
    prof = json.load(open(bf, encoding='utf-8'))
    wm = prof.get('watermark')
    if not isinstance(wm, dict): return prof          # old flat brand file
    return {**{k: v for k, v in wm.items() if not k.startswith('_')}, 'handle': prof['handle']}

def main():
    if len(sys.argv) != 4: sys.exit(__doc__)
    src, bf, dst = sys.argv[1:]
    brand = load_brand(bf)
    W, H = probe_size(src)
    mark, (x, y) = make_mark(brand, W, H, os.path.dirname(os.path.abspath(bf)))
    if brand.get('color', 'auto') == 'auto':     # pick dark or light ink from the picture behind the mark
        with tempfile.TemporaryDirectory() as td:
            fr = src
            if not src.lower().endswith(('.jpg', '.jpeg', '.png')):
                fr = os.path.join(td, 'f.png'); subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', '3', '-i', src, '-frames:v', '1', fr])
            g = Image.open(fr).convert('L').crop((x, y, x + mark.size[0], y + mark.size[1]))
            bg = ImageStat.Stat(g).mean[0]
        mark, (x, y) = make_mark(brand, W, H, os.path.dirname(os.path.abspath(bf)), bg)
    if src.lower().endswith(('.jpg', '.jpeg', '.png')):
        im = Image.open(src).convert('RGBA'); im.alpha_composite(mark, (x, y))
        im.convert('RGB').save(dst, quality=95); print(dst); return
    with tempfile.TemporaryDirectory() as td:
        mp = os.path.join(td, 'mark.png'); mark.save(mp)
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', src, '-i', mp, '-filter_complex', f'[0:v][1:v]overlay={x}:{y}:format=auto',
                               '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', dst])
    print(dst)

if __name__ == '__main__': main()
