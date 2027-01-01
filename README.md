# AD Foods

Aaradhana Dairy Products and Foods business website: realistic 3D scenes that follow the scroll, a few premium sweets, a gift box to fill, and ordering by WhatsApp or phone. Staff change the number, email, sweets and festival looks themselves in a small portal.

## Put it live

The site needs hosting with PHP 8.1 or later. No database and no build step.

1. Upload everything except `tools/` to the website folder.
2. Make sure PHP can write to `data/` and `staff/private/`.
3. Type a secret code in `staff/setup-code.php`, open `/staff/` and create the staff account. Then empty the code again.
4. Sign in and check the mobile number. Every call and WhatsApp button uses it.

Use HTTPS, so that the staff password is not sent in the clear.

When you upload a new version, keep `data/site.json` and `staff/private/` on the server. They hold the staff's changes and the account. If the password is lost, delete `staff/private/account.php` and repeat step 3.

## Festivals

On its dates a festival gives the site a greeting, decorations and a colour. Staff set this under Festivals in the portal: the dates, whether they repeat every year, the greeting and the button. Dates that follow the moon (Holi, Raksha Bandhan, Janmashtami, Navratri, Diwali) are filled in for 2027 and need new dates each year.

To see one at any time, add `?festival=diwali` to the address. `?festival=off` shows the normal site.

## Files

- `data/default.json`: starting details. To add a sweet, copy a line and put its photo in `images/<id>.webp`.
- `staff/`: the staff portal.
- `js/app.js`: sweets, order list and contact details. `js/festival.js`: festival looks. `js/stage.js`: plays the 3D scenes.
- `frames/`: the rendered scenes. Files ending in `-small` are for phones.
- `images/logo.svg`, `logo-on-light.svg`, `icon.svg`, `favicon.svg`: the logo and icons.

To run it on your computer: `php -S localhost:8000`

## Change a 3D scene

The scenes are modelled in code and rendered with Blender (`pip install bpy==4.5.18 pillow numpy`, Python 3.11, and ffmpeg):

    mkdir -p renders
    W=960 H=860 SPP=7 N=30 python tools/render_scenes.py penda all renders
    python tools/make_frames.py penda

Scenes: thali, penda, katri, truffle and gulkand as above; box with `W=1000 H=900 SPP=10 N=34`; trip with `W=4200 H=2600 SPP=8 N=3`; decor with `W=300 H=300 SPP=24 N=3`. One image takes about 20 seconds on a 4-core computer.
