# Mithai Mahal

Scrolling walks the visitor through six painted palace rooms, each with one sweet. All sweets are listed after the last room.

- `index.html`, `style.css`, `mahal.js`: the page, its look and the walk.
- `frames/`: the pictures of the walk, one file for wide screens and one for phones.
- `data.js`: reads the shop's details.

The number, email, address, hours, sweets and prices come from `../data/`, which the staff portal in `../staff/` saves. The six sweets in the rooms are part of the pictures. If staff hide one of them, its room says "Coming soon". The other Aaradhana sites are not changed by this one.

To see it, run `php -S localhost:8000` in the main folder and open `http://localhost:8000/mithai-mahal/`.

The 3D scenes are made with the scripts in `../mithai-town/tools/`.
