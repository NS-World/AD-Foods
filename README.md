# AD Foods

Aaradhana Dairy Products and Foods business website: a short, cinematic site with realistic 3D scenes, a few premium sweets, and ordering by WhatsApp or phone. Staff change the details themselves in a small portal.

## Put it live

The site needs hosting with PHP 8.1 or later. No database and no build step.

1. Upload everything except `tools/` to the website folder.
2. Make sure PHP can write to `data/` and `staff/private/`.
3. Type a secret code in `staff/setup-code.php`, open `/staff/` and create the staff account. Then empty the code again.
4. Sign in and check the mobile number. Every call and WhatsApp button uses it.

Use HTTPS, so that the staff password is not sent in the clear.

When you upload a new version, keep `data/site.json` and `staff/private/` on the server. They hold the staff's changes and the account. If the password is lost, delete `staff/private/account.php` and repeat step 3.

## Files

- `data/default.json`: starting details. To add a sweet, copy a line and put its photo in `images/<id>.webp`.
- `staff/`: the staff portal.
- `js/film.js`: plays the 3D scenes while scrolling.
- `frames/`: the rendered scenes.
- `images/logo.svg`, `logo-on-light.svg`, `icon.svg`, `favicon.svg`: the logo and icons.

To run it on your computer: `php -S localhost:8000`

## Change a 3D scene

The scenes are modelled in code and rendered with Blender (`pip install bpy==4.5.18 pillow`, Python 3.11, and ffmpeg):

    mkdir -p renders/full
    W=1280 H=720 SPP=7 N=24 python tools/render_scenes.py thali all renders/full
    RENDERS=renders python tools/make_frames.py thali

Scenes and their `N`: thali 24, box 28, penda 32, katri 32. One image takes about half a minute on a 4-core computer.
