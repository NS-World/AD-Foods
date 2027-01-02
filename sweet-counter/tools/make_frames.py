# Grades the sweet-counter renders (RENDERS folder), adds in-between pictures and packs them for the web.
import glob, io, os, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageEnhance as E, ImageFilter as F
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); work = os.environ['RENDERS']
def grade(im, sat=1.28, con=1.06, br=1.04):
    im = im.convert('RGBA'); a = im.getchannel('A'); c = E.Brightness(E.Contrast(E.Color(im.convert('RGB')).enhance(sat)).enhance(con)).enhance(br); c.putalpha(a); return c
def blur(x, r):
    for ax in (0, 1):
        p = np.pad(x, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode='edge').cumsum(ax); n = x.shape[ax]; x = (np.take(p, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(p, range(n), ax)) / (2 * r + 1)
    return x
def calm(im, r=5, px=60):   # smooth shadow, soft picture edges
    a = np.asarray(im).copy(); al = a[..., 3].astype(float); core = ((a[..., :3].max(2) >= 26) & (al > 12)) | (al > 246); core = np.asarray(Image.fromarray((core * 255).astype('uint8')).filter(F.MaxFilter(5))) > 0
    soft = lambda x: blur(blur(x, r), r); free = (~core).astype(float); s = soft(al * free) / np.maximum(soft(free), .02); s[s < 5] = 0; h, w = al.shape
    e = lambda n: np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / px, 0, 1); m = np.outer(e(h), e(w)); m = m * m * (3 - 2 * m)
    a[..., 3] = np.where(core, al, np.minimum(s, 255) * .8 * m); a[..., :3][~core] = (8, 40, 36); return Image.fromarray(a)
def between(ims, d, k):
    w, h = ims[0].size; subprocess.run(['rm', '-rf', d]); os.makedirs(d + '/i')
    for i, im in enumerate(ims + ims[-1:] * 2): a = np.asarray(im).astype(float); q = a[..., 3:] / 255; Image.fromarray(np.concatenate([a[..., :3] * q, np.repeat(a[..., 3:], 3, 2)], 1).astype('uint8')).save(f'{d}/{i:03d}.png')
    subprocess.run(f'ffmpeg -v error -y -framerate 10 -i {d}/%03d.png -vf minterpolate=fps={10 * k}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none -start_number 0 {d}/i/%03d.png', shell=True, check=True); out = []
    for i in range(k * (len(ims) - 1) + 1):
        if i % k == 0: out.append(ims[i // k]); continue
        s = np.asarray(Image.open(f'{d}/i/{i:03d}.png').convert('RGB')).astype(float); al = s[:, w:, :1]; out.append(Image.fromarray(np.concatenate([np.clip(s[:, :w] * 255 / np.maximum(al, 1), 0, 255), al], 2).astype('uint8')))
    return out
def pack(n, ims, q):
    data = []
    for im in ims: b = io.BytesIO(); im.save(b, 'WEBP', quality=q, alpha_quality=75, method=5); data.append(b.getvalue())
    open(f'{root}/frames/{n}.bin', 'wb').write(struct.pack(f'<{len(data) + 1}I', len(data), *map(len, data)) + b''.join(data)); print(n, len(data), sum(map(len, data)) // 1024, 'KB')
for n in sys.argv[1:]:
    src = sorted(glob.glob(f'{work}/{n}-*.png'))
    if n == 'marble':   # drawn here, mirrored so that it repeats
        r = np.random.default_rng(4); h, w = 560, 1000; y, x = np.mgrid[:h, :w].astype(float)
        cloud = lambda k, o: np.asarray(Image.fromarray(r.normal(size=(max(2, h // k), max(2, w // k))).astype('float32')).resize((w, h), Image.BICUBIC)) * o
        wob = cloud(190, 1.1) + cloud(80, .45) + cloud(30, .16) + cloud(10, .05); fade = np.clip(.5 + cloud(130, .5), 0, 1)
        v = np.exp(-np.abs(np.sin((x * .8 + y * 1.7) / 230 + wob)) * 26) * fade + .6 * np.exp(-np.abs(np.sin((x * 1.3 - y * .7) / 300 + 1.4 * wob)) * 45) * (1 - fade)
        g = (1 - .13 * v - .012 * wob) * (.93 + .07 * y / h); im = np.clip(np.stack([g * 244, g * 248, g * 244], 2), 0, 255).astype('uint8'); Image.fromarray(np.concatenate([im, im[:, ::-1]], 1)).save(f'{root}/img/marble.webp', quality=86, method=5)
    elif n == 'wall':
        im = grade(Image.open(src[0]), 1.2, 1.02, 1.05).convert('RGB'); a = np.asarray(im); lo, hi = 226, 1783   # mirror through the middle of a pot, so the join cannot be seen
        a = a[:, lo:hi]; Image.fromarray(np.concatenate([a, a[:, ::-1]], 1)).resize((2 * (hi - lo) * 4 // 5, 800), Image.LANCZOS).save(f'{root}/img/wall.webp', quality=72, method=5)
    elif n == 'shutter':
        im = Image.open(src[0]).convert('RGB'); f = np.asarray(im, float); pk = (f[..., 0] - f[..., 1] > 30)[..., None]; im = Image.fromarray(np.where(pk, np.clip((f - f.mean(2, keepdims=True) * .3) * (1.35, 1.0, 1.75), 0, 255), f).astype('uint8')); im.save(f'{root}/img/shutter.webp', quality=80, method=5); g = f.mean(2); g = np.clip(g / np.percentile(g, 92), .35, 1.06)[..., None]; Image.fromarray(np.clip(g * (255, 240, 208), 0, 255).astype('uint8')).save(f'{root}/img/paint.webp', quality=76, method=5)
    elif n == 'cans': calm(grade(Image.open(src[0]), 1, 1.05, 1.05), 7, 90).save(f'{root}/img/cans.webp', quality=82, method=5)
    else:
        ims = [calm(grade(Image.open(p).crop((50, 90, 720, 600)) if n == 'scale' else Image.open(p))) for p in src]; pack(n, ims if n == 'scale' else between(ims, f'{work}/i-{n}', 3), 78 if n == 'scale' else 70)
