# The Thabdi Penda story

A second, separate site for Aaradhana Dairy Farm. One penda tells the whole story as you scroll. The main site in the folder above is not changed by it.

- `index.html`, `style.css`: the page and its look.
- `film.js`: picks the picture for the scroll position. All timings are in screen heights.
- `shop.js`: reads the number, email, address, sweets and prices from `../data/`, which the staff portal in `../staff/` saves. Product photos and the logo come from `../images/`.
- `frames/`: the rendered pictures. Files ending in `-tall` are for phones.

To see it, run `php -S localhost:8000` in the main folder and open `http://localhost:8000/penda-story/`.

To render again, use Blender 4.5 as a Python module (`pip install bpy==4.5.18`), then run `tools/render.py` and pack the pictures with `tools/make_frames.py`:

    W=1280 H=720 SPP=7 N=136 python tools/render.py story all renders/w
    W=540 H=960 SPP=7 N=136 python tools/render.py story all renders/p
    RENDERS=renders python tools/make_frames.py

Do the same for `evening` (N=25) and `macro` (N=10).
