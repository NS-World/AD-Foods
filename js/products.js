// The catalogue. To add an item, copy a line and put its photo in images/.
// unit:  "weight" (250 g / 500 g / 1 kg) or "piece"
// price: leave null to hide it, or write text such as "₹800 per kg"
const CATEGORIES = [
  ["penda", "Penda"],
  ["kaju", "Kaju sweets"],
  ["dryfruit", "Dryfruit sweets"],
  ["fusion", "Chocolate and fusion"],
  ["assorted", "Halwa and mixes"],
  ["chilled", "Chilled"],
];

const PRODUCTS = [
  { id: "thabdi-penda", cat: "penda", name: "Thabdi Penda", text: "Our famous penda, topped with pista.", unit: "weight", price: null },
  { id: "kesar-penda", cat: "penda", name: "Kesar Penda", text: "Saffron penda finished with almond.", unit: "weight", price: null },
  { id: "milk-peda", cat: "penda", name: "Special Milk Peda", text: "Pure milk, traditional milky flavour.", unit: "weight", price: null },
  { id: "kaju-katli", cat: "kaju", name: "Kaju Katli", text: "Cashew katli with less sugar.", unit: "weight", price: null },
  { id: "kesar-kaju-katli", cat: "kaju", name: "Kesar Kaju Katli", text: "Cashew katli with saffron.", unit: "weight", price: null },
  { id: "kaju-exotica", cat: "kaju", name: "Kaju Exotica", text: "Soft cashew squares with nuts through them.", unit: "weight", price: null },
  { id: "kaju-honey", cat: "kaju", name: "Kaju Honey", text: "Cashew rounds topped with chopped nuts.", unit: "weight", price: null },
  { id: "kaju-kesar-jalebi", cat: "kaju", name: "Kaju Kesar Jalebi", text: "Cashew and saffron in a jalebi swirl.", unit: "weight", price: null },
  { id: "anjeer-cutlet", cat: "dryfruit", name: "Dryfruit Anjeer Cutlet", text: "Fig and dryfruit, cut in diamonds.", unit: "weight", price: null },
  { id: "anjeer-katli", cat: "dryfruit", name: "Anjeer Katli", text: "Pure milk and rich anjeer crush.", unit: "weight", price: null },
  { id: "dryfruit-katli", cat: "dryfruit", name: "Dryfruit Katli", text: "Pure milk with dryfruit and jelly.", unit: "weight", price: null },
  { id: "dryfruit-roll", cat: "dryfruit", name: "Dryfruit Roll", text: "Pure milk with crunchy nuts.", unit: "weight", price: null },
  { id: "nutty-roll", cat: "dryfruit", name: "Nutty Roll", text: "Premium dryfruit with white chocolate.", unit: "weight", price: null },
  { id: "pista-truffle", cat: "fusion", name: "Pista Truffle", text: "Real milk, white chocolate and pista.", unit: "weight", price: null },
  { id: "choco-marble", cat: "fusion", name: "Choco Marble", text: "Nut-filled bars with a marbled chocolate top.", unit: "weight", price: null },
  { id: "biscoff-crunch", cat: "fusion", name: "Biscoff Crunch", text: "Biscoff-coated bites with a creamy centre.", unit: "weight", price: null },
  { id: "biscoff-exotica", cat: "fusion", name: "Biscoff Exotica", text: "Milky, creamy flavour with Biscoff biscuits.", unit: "weight", price: null },
  { id: "cookie-exotica", cat: "fusion", name: "Cookie Exotica", text: "Milk sweet with chocolate cookie pieces.", unit: "weight", price: null },
  { id: "bombay-halwa", cat: "assorted", name: "Bombay Halwa", text: "Four flavours in one box, in pure desi ghee.", unit: "weight", price: null },
  { id: "mix-sweets", cat: "assorted", name: "Mix Sweets", text: "A box from our premium range.", unit: "weight", price: null },
  { id: "gulkand-plaza", cat: "chilled", name: "Gulkand Plaza", text: "A rose-infused chena delight.", unit: "piece", price: null },
  { id: "badam-shake", cat: "chilled", name: "Badam Shake", text: "A custard and almond delight.", unit: "piece", price: null },
];
