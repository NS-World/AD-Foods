# Mithai Town

A map of a small town made of sweets. Drag to look around, zoom with the wheel or two fingers, and tap a place to read about its sweet and order it on WhatsApp. It opens in daylight or at night depending on the visitor's clock.

- `index.html`, `style.css`, `town.js`: the page, its look and the map.
- `img/`: the town by day and by night, and `town.json` with the position of each sweet.
- `data.js`: reads the shop's details.

The number, email, address, hours, sweets and prices come from `../data/`, which the staff portal in `../staff/` saves. A sweet that is not on the map still gets a button at the bottom. The other Aaradhana sites are not changed by this one.

To see it, run `php -S localhost:8000` in the main folder and open `http://localhost:8000/mithai-town/`.

To render the 3D pictures of all three new sites again:

    N=2 W=2700 H=1800 SPP=10 python tools/render.py town all renders
    N=121 W=1120 H=630 SPP=5 python tools/render.py palace all renders/w
    N=121 W=540 H=960 SPP=5 python tools/render.py palace all renders/p
    FAST=$(python -c "print(','.join(str(2*i+1) for i in range(119) if i%20>=9))")
    N=241 W=1120 H=630 SPP=4 python tools/render.py palace $FAST renders/w2
    N=241 W=540 H=960 SPP=4 python tools/render.py palace $FAST renders/p2
    N=24 W=300 H=300 SPP=6 python tools/render.py kaju-katri all renders/one
    RENDERS=renders python tools/make_images.py town mahal drop
