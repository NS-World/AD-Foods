// The catalogue, by category.
// photos: items shown as a card. The photo is images/<id>.webp.
//   [id, name, short text, other words people may search]
// names:  items without a photo yet, shown as a list.
//   To give one a photo, move it to photos and add the picture.
// Items sold by piece, not weight, go in BY_PIECE.
// PRICES: add a line to show a price, e.g. "Kaju Katri": "₹900 per kg".
const CATEGORIES = [
  { id: "milk", name: "Milk sweets", photos: [
      ["thabdi-penda", "Thabdi Penda", "Our famous penda, topped with pista."],
      ["kesar-penda", "Kesar Penda", "Saffron penda finished with almond."],
      ["milk-peda", "Special Milk Peda", "Pure milk, traditional milky flavour."],
      ["anjeer-katri", "Anjeer Katri", "Pure milk and rich anjeer crush.", "katli"],
      ["dry-fruit-katri", "Dry Fruit Katri", "Pure milk with dry fruit and jelly.", "katli dryfruit"],
      ["dry-fruit-roll", "Dry Fruit Roll", "Pure milk with crunchy nuts.", "dryfruit"],
      ["nutty-roll", "Nutty Roll", "Premium dry fruit with white chocolate."],
      ["pista-truffle", "Pista Truffle", "Real milk, white chocolate and pista."],
      ["choco-marble", "Choco Marble", "Nut-filled bars with a marbled chocolate top."],
      ["cookie-exotica", "Cookie Exotica", "Milk sweet with chocolate cookie pieces."],
      ["bombay-halwa", "Bombay Halwa", "Four flavours in one box, in pure desi ghee.", "mumbai"],
      ["mix-sweets", "Mix Sweets", "A box from our premium range."],
    ], names: ["Thabdi", "Safed Penda", "Mawa Penda", "Safed Barfi", "Kesar Barfi", "Chocolate Barfi", "Anjeer Barfi", "Mango Barfi", "Orange Barfi", "Jelly Barfi", "Gulab Kalakand", "Dulari", "Topra Pak", "Anjeer Pak", "Khajur Pak", "Sangam Katri", "Gulab Katri", "Rose Petal Ladoo", "Chocolate Chips Ladoo", "Kashmiri Ladoo", "Butterscotch Ladoo", "Paneer Ladoo", "Motichoor Ladoo", "Brij Ladoo", "Dry Fruit Kesar Vati", "American Dry Roll", "Five Star Roll", "Chocolate Cream Roll", "Jamfal Slice", "Pista Slice", "Anjeer Bowl", "Kesar Pista Bite", "Bounty Bite", "Brownie Butterscotch"] },
  { id: "dryfruit", name: "Dry fruit sweets", photos: [
      ["kaju-katri", "Kaju Katri", "Made from cashew, with less sugar.", "katli"],
      ["kesar-kaju-katri", "Kesar Kaju Katri", "Kaju katri with saffron.", "katli"],
      ["kaju-honey", "Kaju Honey", "Cashew rounds topped with chopped nuts."],
      ["kaju-kesar-jalebi", "Kaju Kesar Jalebi", "Cashew and saffron in a jalebi swirl."],
      ["kaju-exotica", "Kaju Exotica", "Soft cashew squares with nuts through them."],
      ["biscoff-exotica", "Biscoff Exotica", "Milky, creamy flavour with Biscoff biscuits."],
      ["biscoff-crunch", "Biscoff Crunch", "Biscoff-coated bites with a creamy centre."],
      ["anjeer-cutlet", "Dry Fruit Anjeer Cutlet", "Fig and dry fruit, cut in diamonds.", "dryfruit"],
    ], names: ["Kesar Anjeer Katri", "Kaju Apple", "Kaju Anjeer Roll", "Kaju Kesar Roll", "Cookies n Crunch", "Roasted Punch"] },
  { id: "shrikhand", name: "Shrikhand", note: "Made only from pure milk, with no milk powder. Ask us about Ice Cream Shrikhand and Mattho too.", photos: [],
    names: ["Dry Fruit Shrikhand", "Rajasthani Mewa Shrikhand", "Kesar Pista Shrikhand", "American Nut Shrikhand", "Mawa Badam Shrikhand", "Raj Bhog Shrikhand", "Chocolate Almond Shrikhand", "Afghani Mewa Shrikhand", "Roasted Pista Shrikhand"] },
  { id: "liquid", name: "Liquid sweets", note: "Thabdi Rabdi is our signature. Have a flavour in mind? We can make a sample rabdi for you.", photos: [
      ["gulkand-plaza", "Gulkand Plaza", "A rose-infused chena delight."],
      ["badam-shake", "Badam Shake", "A custard and almond delight."],
    ], names: ["Thabdi Rabdi", "Basundi", "Angoor Rabdi", "Kesar Angoor Rabdi", "Dry Fruit Rabdi", "Kesar Dry Fruit Rabdi", "Kesar Angoor Dry Fruit Rabdi", "Red Velvet Rabdi", "Caramel Carnival", "Biscoff Blast"] },
];
const BY_PIECE = ["Badam Shake"];
const PRICES = {};
