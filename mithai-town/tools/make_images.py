# Turns the renders of render.py into web pictures for mithai-town, mithai-mahal and mithai-drop.
# RENDERS holds town-000.png, town-001.png and town.json, w/ and p/ (palace-*.png) and one/ (<sweet>-*.png).
# Usage: RENDERS=folder python make_images.py town|mahal|drop ...
import glob, io, os, shutil, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageEnhance as E
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); work = os.environ['RENDERS']
def grade(im, sat, con, br=1): return E.Brightness(E.Contrast(E.Color(im.convert('RGB')).enhance(sat)).enhance(con)).enhance(br)
if 'town' in sys.argv:
    for p, n, s, g in (('000', 'day', 1.18, 1), ('001', 'night', 1.12, .76)):
        if os.path.exists(f'{work}/town-{p}.png'): grade(Image.open(f'{work}/town-{p}.png'), s, 1.05).point(lambda v: round(255 * (v / 255) ** g)).save(f'{root}/mithai-town/img/{n}.webp', quality=80, method=6)
    shutil.copy(f'{work}/town.json', f'{root}/mithai-town/img/town.json')
if 'mahal' in sys.argv:
    for d, tag in (('w', ''), ('p', '-tall')):
        src = sorted(glob.glob(f'{work}/{d}/palace-*.png')); t = f'{work}/i-{d}'
        if not src: continue
        subprocess.run(['rm', '-rf', t]); os.makedirs(t + '/i'); ims = [grade(Image.open(p), 1.14, 1.05, 1.1) for p in src]
        for i, im in enumerate(ims + ims[-1:] * 2): im.save(f'{t}/{i:03d}.png')
        subprocess.run(f'ffmpeg -v error -y -framerate 10 -i {t}/%03d.png -vf minterpolate=fps=20:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none -start_number 0 {t}/i/%03d.png', shell=True, check=True); data = []
        real = lambda i: f'{work}/{d}2/palace-{i:03d}.png'   # where the camera is fast, made-up pictures smear, so those are rendered too
        for i in range(2 * len(ims) - 1): b = io.BytesIO(); (ims[i // 2] if i % 2 == 0 else grade(Image.open(real(i)), 1.14, 1.05, 1.1) if os.path.exists(real(i)) else Image.open(f'{t}/i/{i:03d}.png').convert('RGB')).save(b, 'WEBP', quality=72, method=5); data.append(b.getvalue())
        open(f'{root}/mithai-mahal/frames/walk{tag}.bin', 'wb').write(struct.pack(f'<{len(data) + 1}I', len(data), *map(len, data)) + b''.join(data)); print('walk' + tag, len(data), sum(map(len, data)) // 1024, 'KB')
if 'drop' in sys.argv:   # one sheet of 6 x 4 pictures for each sweet
    for first in sorted(glob.glob(f'{work}/one/*-000.png')):
        n = os.path.basename(first)[:-8]; src = sorted(glob.glob(f'{work}/one/{n}-0*.png')); S = 240; sheet = Image.new('RGBA', (6 * S, 4 * S))
        if len(src) < 24: print('unfinished', n); continue
        for i, p in enumerate(src): im = Image.open(p).convert('RGBA'); a = im.getchannel('A'); im = grade(im, 1.2, 1.06, 1.05); im.putalpha(a); sheet.paste(im.resize((S, S), Image.LANCZOS), (i % 6 * S, i // 6 * S))
        sheet.save(f'{root}/mithai-drop/frames/{n}.webp', quality=82, method=5); print(n, os.path.getsize(f'{root}/mithai-drop/frames/{n}.webp') // 1024, 'KB')
