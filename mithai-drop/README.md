# Mithai Drop

A toy for ordering. Sweets can be picked up, thrown and dropped in the box, and every sweet in the box adds 250 g to the WhatsApp order. The buttons at the top do the same without dragging.

- `index.html`, `style.css`, `drop.js`: the page, its look and the physics.
- `frames/`: one sheet of 24 pictures per sweet, showing a full turn.
- `data.js`: reads the shop's details.

The number, email, address, hours, sweets and prices come from `../data/`, which the staff portal in `../staff/` saves. A sweet without a 3D sheet appears with its photo. The other Aaradhana sites are not changed by this one.

To see it, run `php -S localhost:8000` in the main folder and open `http://localhost:8000/mithai-drop/`.

The 3D scenes are made with the scripts in `../mithai-town/tools/`.
