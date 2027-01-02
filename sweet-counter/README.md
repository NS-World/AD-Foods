# The sweet counter

A third, separate site for Aaradhana Dairy Farm. The painted shutter rolls up, you walk along the sweet counter, and your order goes on a brass scale. The other two sites are not changed by it.

- `index.html`, `style.css`, `shop.js`: the page, its look, and the counter, scale and order.
- `frames/`: one file per sweet with pictures from every angle, and the scale filling up.
- `img/`: shutter, shop wall, marble and milk cans.

The number, email, address, hours, sweets, prices and festivals come from `../data/`, which the staff portal in `../staff/` saves. The twelve sweets on show now have a 3D tray. Any other sweet that staff switch on appears with its photo from `../images/`.

To see it, run `php -S localhost:8000` in the main folder and open `http://localhost:8000/sweet-counter/`.

To render again, use Blender 4.5 as a Python module (`pip install bpy==4.5.18`), then pack the pictures:

    N=13 W=640 H=520 SPP=8 python tools/render.py kaju-katri all renders
    RENDERS=renders python tools/make_frames.py kaju-katri
