# Grades the transparent renders, adds in-between frames and saves them for the web.
import subprocess, sys, os, glob, io, json, struct
import numpy as np
from PIL import Image, ImageEnhance as E, ImageFilter as F
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = root + '/frames'; work = os.environ.get('RENDERS', root + '/renders')
def grade(im, sat=1.32, con=1.08):
    a = im.getchannel('A'); c = E.Contrast(E.Color(im.convert('RGB')).enhance(sat)).enhance(con); c.putalpha(a); return c
def box_blur(x, r):
    for ax in (0, 1):
        p = np.pad(x, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode='edge').cumsum(ax); n = x.shape[ax]
        x = (np.take(p, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(p, range(n), ax)) / (2 * r + 1)
    return x
# The soft shadow is plain black with a varying alpha. Smoothing it makes it clean and the files small.
def calm(im, r=6):
    a = np.asarray(im).copy(); al = a[..., 3].astype(float); core = (a[..., :3].max(2) >= 26) & (al > 12); core = np.asarray(Image.fromarray((core * 255).astype('uint8')).filter(F.MaxFilter(5))) > 0
    soft = lambda x: box_blur(box_blur(x, r), r)
    free = (~core).astype(float); s = soft(al * free) / np.maximum(soft(free), .02); s[s < 5] = 0
    a[..., 3] = np.where(core, al, np.minimum(s, 255)); a[..., :3][~core] = 0; return Image.fromarray(a)
def feather(im, px=90):
    w, h = im.size; x = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / px, 0, 1); y = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / px, 0, 1)
    m = np.outer(y, x); m = m * m * (3 - 2 * m); a = np.asarray(im).copy(); a[..., 3] = a[..., 3] * m; return Image.fromarray(a)
# One file per scene: the number of pictures, the size of each, then the pictures. Phones get smaller, fewer ones.
def pack(n, ims, q=66, skip=2):
    for tag, use, w, k in (('', ims, ims[0].width, q), ('-small', ims[::skip], 680, q - 4)):
        data = []
        for im in use:
            b = io.BytesIO(); (im if w == im.width else im.resize((w, im.height * w // im.width), Image.LANCZOS)).save(b, 'WEBP', quality=k, alpha_quality=80, method=5); data.append(b.getvalue())
        open(f'{out}/{n}{tag}.bin', 'wb').write(struct.pack(f'<{len(data) + 1}I', len(data), *map(len, data)) + b''.join(data)); print(n + tag, len(data), sum(map(len, data)) // 1024, 'KB')
def plates(n):
    src = sorted(glob.glob(f'{work}/{n}-*.png')); d = f'{work}/g-{n}'; subprocess.run(['rm', '-rf', d]); os.makedirs(d + '/i')
    ims = [feather(calm(grade(Image.open(p).convert('RGBA')))) for p in src]; w, h = ims[0].size
    for i, im in enumerate(ims + ims[-1:] * 2):
        a = np.asarray(im).astype(float); k = a[..., 3:] / 255; s = np.concatenate([a[..., :3] * k, np.repeat(a[..., 3:], 3, 2)], 1); Image.fromarray(s.astype('uint8')).save(f'{d}/{i:03d}.png')
    subprocess.run(f"ffmpeg -v error -y -framerate 10 -i {d}/%03d.png -vf minterpolate=fps=20:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none -start_number 0 {d}/i/%03d.png", shell=True, check=True)
    fr = sorted(glob.glob(d + '/i/*.png')); k = 2 * len(src) - 1; print(n, len(src), len(fr), 'use', k)
    done = []
    for i in range(k):
        if i % 2 == 0: im = ims[i // 2]
        else:
            s = np.asarray(Image.open(fr[i]).convert('RGB')).astype(float); al = s[:, w:, 0:1]; im = Image.fromarray(np.concatenate([np.clip(s[:, :w] * 255 / np.maximum(al, 1), 0, 255), al], 2).astype('uint8'))
        done.append(im)
    pack(n, done)
def box():
    src = sorted(glob.glob(f'{work}/box-*.png')); ims = [feather(calm(grade(Image.open(p).convert('RGBA'), 1.25))) for p in src]; pack('box', ims, 80, 1)
    # where each sweet sits in the pictures that show the sweets alone, as a share of the width
    az, el = np.radians(-20), np.radians(44); T = np.array([.1, .3, 1.75]); back = np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)]); right = np.array([np.cos(az), np.sin(az), 0]); up = np.array([-np.sin(az) * np.sin(el), np.cos(az) * np.sin(el), np.cos(el)])
    W, H = ims[0].size; C = []
    for i in range(12):
        v = np.array([-3.1 + (i % 4 + .5) * 1.55, 2.35 - (i // 4 + .5) * 4.7 / 3, .42]) - T; f = 62 / 36 / (25.5 - v @ back); C.append(((.5 + v @ right * f) * W, (.45 - v @ up * f) * W))
    spots = []
    for im in ims[29:34]:
        y, x = np.nonzero(np.asarray(im)[..., 3] > 60); who = np.argmin([(x - a) ** 2 + (y - b) ** 2 for a, b in C], 0); spots.append([[round(float(t) / W, 4) for t in (x[who == i].min() - 1, y[who == i].min() - 1, np.ptp(x[who == i]) + 3, np.ptp(y[who == i]) + 3)] for i in range(12)])
    json.dump(spots, open(f'{out}/box.json', 'w'))
def decor():
    for i, n in enumerate(['marigold', 'diya', 'petal']):
        im = grade(Image.open(f'{work}/decor-{i:02d}.png').convert('RGBA'), 1.35); im = im.crop(im.getchannel('A').point(lambda v: 255 * (v > 20)).getbbox()); im.thumbnail((220, 220)); im.save(f'{root}/images/decor-{n}.webp', quality=82, method=5)
def trip():
    os.makedirs(f'{out}/trip', exist_ok=True)
    for i, n in enumerate(['model', 'truck', 'front']):
        im = grade(Image.open(f'{work}/trip-{i:02d}.png').convert('RGBA'), 1.15, 1.03); im.save(f'{out}/trip/{n}.webp', quality=80, alpha_quality=80, method=5)
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(f'{out}/trip/{n}-small.webp', quality=78, alpha_quality=80, method=5)
for n in sys.argv[1:]: {'box': box, 'trip': trip, 'decor': decor}.get(n, lambda: plates(n))()
