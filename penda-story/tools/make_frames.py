# Grades the penda-story renders, adds in-between frames and packs them for the web.
# RENDERS holds w/ (1280x720) and p/ (540x960), each with story-*.png, evening-*.png and macro-*.png.
import glob, io, os, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageEnhance as E, ImageFilter as F
work = os.environ['RENDERS']; out = os.environ.get('OUT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/frames')
def grade(p, sat=1.16, con=1.07):
    return E.Contrast(E.Color(Image.open(p).convert('RGB')).enhance(sat)).enhance(con)
def between(ims, d, k=2):   # k - 1 new pictures between every two
    if len(ims) < 2 or k < 2: return ims
    subprocess.run(['rm', '-rf', d]); os.makedirs(d + '/i'); [im.save(f'{d}/{i:03d}.png') for i, im in enumerate(ims + ims[-1:] * 2)]
    subprocess.run(f'ffmpeg -v error -y -framerate 10 -i {d}/%03d.png -vf minterpolate=fps={10 * k}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none -start_number 0 {d}/i/%03d.png', shell=True, check=True)
    return [ims[i // k] if i % k == 0 else Image.open(f'{d}/i/{i:03d}.png').convert('RGB') for i in range(k * (len(ims) - 1) + 1)]
def story(d):   # numbered out of 136; the slow opening may hold only every third picture
    have = {int(p[-7:-4]): p for p in glob.glob(f'{work}/{d}/story-*.png')}; k = 1 if 1 in have else 3
    return between([grade(have[i]) for i in range(0, 46, k)], f'{work}/i-{d}-story', k) + [grade(have[i]) for i in range(46, 136)]
def enc(im, q): b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=5); return b.getvalue()
def pack(n, tag, ims, q):
    data = [enc(im, q) for im in ims]; open(f'{out}/{n}{tag}.bin', 'wb').write(struct.pack(f'<{len(data) + 1}I', len(data), *map(len, data)) + b''.join(data)); print(n + tag, len(data), sum(map(len, data)) // 1024, 'KB')
for d, tag in (('w', ''), ('p', '-tall')):
    if len(sys.argv) > 1 and d != sys.argv[1]: continue
    for n, q in (('story', 74), ('evening', 76), ('macro', 72)):
        ims = story(d) if n == 'story' else between([grade(p) for p in sorted(glob.glob(f'{work}/{d}/{n}-*.png'))], f'{work}/i-{d}-{n}')
        if n == 'story': enc_ = enc(ims[0], 74); open(f'{out}/poster{tag}.webp', 'wb').write(enc_)
        if n == 'evening':   # the last picture as a line drawing
            g = ims[-1].convert('L').filter(F.GaussianBlur(1.1)); a = np.asarray(g, float); b = np.asarray(g.filter(F.GaussianBlur(3.2)), float)
            e = np.clip(np.abs(a - b) / (b + 14) * 5.2 - .22, 0, 1); rgba = np.zeros((*e.shape, 4), 'uint8'); rgba[..., :3] = (246, 196, 118); rgba[..., 3] = e * 255; Image.fromarray(rgba).save(f'{out}/sketch{tag}.webp', quality=80, method=5)
        pack(n, tag, ims, q)
