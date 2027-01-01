# Grades the renders, adds in-between frames and saves them for the web.
import subprocess,sys,os,glob
from PIL import Image,ImageEnhance as E
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out=root+'/frames'; work=os.environ.get('RENDERS','/tmp/b')
for n in sys.argv[1:]:
    src=sorted(glob.glob(f'{work}/full/{n}-*.png')); d=f'{work}/g/{n}'; subprocess.run(['rm','-rf',d,f'{out}/{n}']); os.makedirs(d+'/i'); os.makedirs(f'{out}/{n}')
    for i,p in enumerate(src): E.Contrast(E.Color(Image.open(p).convert('RGB')).enhance(1.2)).enhance(1.03).save(f'{d}/{i:03d}.png')
    # the last frame is repeated so that the filter does not drop it
    subprocess.run(f"cp {d}/{len(src)-1:03d}.png {d}/{len(src):03d}.png; cp {d}/{len(src)-1:03d}.png {d}/{len(src)+1:03d}.png; ffmpeg -v error -y -framerate 10 -i {d}/%03d.png -vf minterpolate=fps=20:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none -start_number 0 {d}/i/%03d.png",shell=True,check=True)
    fr=sorted(glob.glob(d+'/i/*.png')); k=2*len(src)-1; print(n,len(src),len(fr),'use',k)
    for i in range(k): Image.open(f'{d}/{i//2:03d}.png' if i%2==0 else fr[i]).convert('RGB').save(f'{out}/{n}/{i:03d}.webp',quality=74,method=5)
