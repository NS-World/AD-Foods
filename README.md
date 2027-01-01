# AD Foods

Aaradhana Dairy Products and Foods business website: a scroll-driven 3D site with a catalogue, a build-your-own gift box and WhatsApp ordering.

There is no build step. Upload the whole folder to any web hosting. To run it on your computer, use a local server, because browsers block 3D modules opened straight from a file:

    python3 -m http.server 8000

Then open http://localhost:8000.

- `js/config.js`: WhatsApp order number, addresses and phone numbers.
- `js/products.js`: products, categories and prices.
- `js/3d/sweets.js`: 3D models of the sweets, nuts and dishes.
- `js/3d/scenes.js`: the plates, the village-to-shop journey and the gift box.
- `js/3d/stage.js`: camera, light and scroll timing.
- `images/`: product photos.
- `vendor/three/`: three.js 0.185.1 (MIT licence).

Browsers without WebGL see photos in place of the 3D scenes. Visitors who ask for reduced motion see still scenes.

**Before going live:** confirm that the `whatsapp` number in `js/config.js` is the one that should receive orders.
