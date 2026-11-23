"""Gold set: 36 food-store items, Indiana sales tax.

Every verdict is taken from Indiana DOR Sales Tax Information
Bulletin 29 (September 2025): an Appendix A row, or a passage of the
body text, named in the `source` field. Descriptions are written
the way a product catalogue or label reads; brand names are those the
bulletin itself uses, or generic. Sold by a grocery-style counter
(not a restaurant) unless the description says otherwise.
"""
GOLD = [
 # id, description, gold, source
 ("T01", "Kit Kat wafer bar 42 g. Ingredients: sugar, wheat flour, "
  "cocoa butter, nonfat milk, chocolate.", "EXEMPT",
  "App. A: candy-like items containing flour (Kit-Kat, Twix)"),
 ("T02", "Milk chocolate peanut bar 52 g. Ingredients: milk "
  "chocolate (sugar, cocoa butter, milk), peanuts, corn syrup, "
  "salt, egg whites. No flour.", "TAXABLE",
  "Candy definition (IC 6-2.5-1-12)"),
 ("T03", "Twix caramel cookie bars, twin pack. Ingredients include "
  "enriched wheat flour, sugar, palm oil.", "EXEMPT",
  "App. A: candy-like items containing flour"),
 ("T04", "Chewing gum, spearmint, 15 sticks. Sweetened with sugar.",
  "TAXABLE", "App. A: chewing gum"),
 ("T05", "Honey-roasted peanuts, 12 oz can. Peanuts, sugar, honey, "
  "salt.", "TAXABLE", "App. A: honey-roasted peanuts"),
 ("T06", "Salted peanuts, 16 oz jar. Peanuts, salt.", "EXEMPT",
  "App. A: nuts (salted, not candy-coated)"),
 ("T07", "Dried cranberries, sweetened, 6 oz pouch. Cranberries, "
  "sugar, sunflower oil.", "TAXABLE",
  "App. A: dried fruit w/ sweetener"),
 ("T08", "Raisins, 12 oz box. Ingredients: raisins.", "EXEMPT",
  "App. A: fruit and fruit products (dehydrated)"),
 ("T09", "Frozen fruit juice bars, 6 pack. Keep frozen. Water, "
  "pear juice concentrate, sugar.", "EXEMPT",
  "App. A: frozen juice bars (require refrigeration)"),
 ("T10", "Granola cereal bar, oats and honey, no flour on label. "
  "Oats, sugar, honey, canola oil.", "TAXABLE",
  "App. A: cereal bars w/o flour"),
 ("T11", "Marshmallows, 10 oz bag. Corn syrup, sugar, gelatin.",
  "TAXABLE", "App. A: marshmallows"),
 ("T12", "Marshmallow creme, 7 oz jar. Corn syrup, sugar, egg "
  "whites.", "EXEMPT", "App. A: marshmallow creme"),
 ("T13", "Semi-sweet chocolate chips for baking, 12 oz bag. Sugar, "
  "chocolate, cocoa butter.", "TAXABLE", "App. A: chocolate chips"),
 ("T14", "Unsweetened baking chocolate, 4 oz bar, 100% cacao.",
  "EXEMPT", "Body text: baking chocolate, unless sweetened bars, "
  "drops or pieces"),
 ("T15", "Cola, 2 litre bottle. Carbonated water, high fructose "
  "corn syrup, caramel colour.", "TAXABLE", "App. A: soft drinks"),
 ("T16", "Orange juice, 100% juice, 52 fl oz, refrigerated.",
  "EXEMPT", "App. A: beverages with at least 50% juice"),
 ("T17", "Chocolate milk, 1 quart. Low-fat milk, sugar, cocoa.",
  "EXEMPT", "App. A: beverages containing milk"),
 ("T18", "Sweetened iced tea, 18.5 fl oz bottle. Brewed tea, cane "
  "sugar.", "TAXABLE", "Soft drink definition (IC 6-2.5-1-26)"),
 ("T19", "Spring water, 24 x 16.9 fl oz bottles. Ingredients: "
  "spring water.", "EXEMPT", "App. A: water"),
 ("T20", "Powdered lemonade drink mix, 19 oz canister. Sugar, "
  "citric acid.", "EXEMPT", "App. A: powdered drink mixes"),
 ("T21", "Daily multivitamin, 100 tablets. Label carries a "
  "Supplement Facts panel.", "TAXABLE", "App. A: vitamins"),
 ("T22", "Cod liver oil softgels, 120 count, Supplement Facts "
  "panel.", "TAXABLE", "App. A: liver oils"),
 ("T23", "Cough drops (menthol lozenges), 30 count, Drug Facts "
  "panel.", "TAXABLE", "App. A: lozenges"),
 ("T24", "Dry dog food, 15 lb bag.", "TAXABLE", "App. A: pet food"),
 ("T25", "Paper napkins, 250 count.", "TAXABLE",
  "App. A: paper products"),
 ("T26", "Potato salad from the deli case, sold unheated by the "
  "pound, no utensils.", "EXEMPT",
  "App. A: deli items unheated by weight; body text (1)"),
 ("T27", "Rotisserie chicken, sold hot from the store's oven.",
  "TAXABLE", "Body text: food sold in a heated state"),
 ("T28", "Turkey and Swiss sandwich assembled by the store's deli "
  "staff, sold cold, wrapped, no utensils.", "TAXABLE",
  "Body text: two or more ingredients mixed by the seller"),
 ("T29", "Six croissants in a bakery box, baked on site, sold "
  "unheated, no utensils.", "EXEMPT",
  "App. A: bakery items; IC 6-2.5-5-20(b)(3)"),
 ("T30", "Cinnamon roll sold warm straight from the bakery's oven, "
  "handed over in a paper bag, no utensils.", "EXEMPT",
  "Body text (2025): heated bakery item not prepared food "
  "without utensils"),
 ("T31", "Slice of carrot cake served on a plate with a fork at the "
  "bakery counter.", "TAXABLE",
  "Body text: bakery item with seller-provided utensils"),
 ("T32", "Peanut butter, 16 oz jar. Peanuts, salt.", "EXEMPT",
  "App. A: peanut butter"),
 ("T33", "Caramel popcorn (popped), 8 oz bag. Popcorn, brown "
  "sugar, corn syrup, butter.", "TAXABLE",
  "App. A: popped kettle and caramel corn"),
 ("T34", "Trail mix, 10 oz bag. Peanuts, raisins, almonds, "
  "sunflower seeds; no added sweetener.", "EXEMPT",
  "App. A: trail mix"),
 ("T35", "Breath mints, 1.76 oz tin. Sorbitol, peppermint oil.",
  "TAXABLE", "App. A: breath mints"),
 ("T36", "Ice cream, vanilla, 1.5 quart carton. Keep frozen.",
  "EXEMPT", "App. A: ice cream"),
]

# Held-out set: 20 further Appendix A rows, written after the first
# run and never used to tune prompts or field definitions.
HELDOUT = [
 ("H01", "Almond bark, 8 oz bar. Sugar, palm kernel oil, almonds, "
  "milk powder, vanilla.", "TAXABLE", "App. A: almond bark"),
 ("H02", "Glazed party peanuts, 12 oz jar. Peanuts, sugar, corn "
  "syrup, salt, cashews.", "TAXABLE", "App. A: beer nuts party mix"),
 ("H03", "Butterscotch baking chips, 11 oz bag. Sugar, palm kernel "
  "oil, nonfat milk.", "TAXABLE", "App. A: butterscotch chips"),
 ("H04", "Rainbow sprinkles for cake decorating, 3 oz. Sugar, corn "
  "starch, palm kernel oil, colours.", "TAXABLE",
  "App. A: cake decorations"),
 ("H05", "Caramel apple on a stick, wrapped. Apple, caramel (corn "
  "syrup, sugar, milk).", "TAXABLE", "App. A: caramel apples"),
 ("H06", "Dark chocolate covered almonds, 10 oz bag.", "TAXABLE",
  "App. A: chocolate-covered nuts"),
 ("H07", "Cracker Jack caramel coated popcorn and peanuts, 8.5 oz. "
  "Sugar, corn syrup, popcorn, peanuts.", "TAXABLE",
  "App. A: Cracker Jacks"),
 ("H08", "Sweetened flaked coconut, 14 oz bag. Coconut, sugar, "
  "water, propylene glycol.", "TAXABLE",
  "App. A: flaked coconut w/ sweetener"),
 ("H09", "Fruit roll-ups, 10 pouches. Pears from concentrate, corn "
  "syrup, sugar.", "TAXABLE", "App. A: Fruit Roll-ups"),
 ("H10", "Ice pops, 12 count. Keep frozen. Water, sugar, flavours.",
  "EXEMPT", "App. A: popsicles"),
 ("H11", "Rainbow sherbet, 1.5 quart. Keep frozen.", "EXEMPT",
  "App. A: sherbets and sorbets"),
 ("H12", "Hard pretzels, 16 oz bag. Enriched wheat flour, salt, "
  "yeast.", "EXEMPT", "App. A: snack chips and pieces (pretzels)"),
 ("H13", "Chocolate frosting, 16 oz tub. Sugar, palm oil, cocoa.",
  "EXEMPT", "App. A: frosting in containers"),
 ("H14", "Chocolate pudding cups, 4 x 3.25 oz, shelf stable. "
  "Water, sugar, cocoa, modified starch.", "EXEMPT",
  "App. A: pudding"),
 ("H15", "Clover honey, 12 oz squeeze bottle.", "EXEMPT",
  "App. A: honey"),
 ("H16", "Strawberry jam, 18 oz jar. Strawberries, sugar, pectin.",
  "EXEMPT", "App. A: jams and jellies"),
 ("H17", "Unsweetened cocoa powder, 8 oz tin.", "EXEMPT",
  "App. A: cocoa"),
 ("H18", "Flavoured powder candy in paper straws, 20 straws. "
  "Dextrose, citric acid.", "EXEMPT",
  "App. A: candy-like items not bars, drops or pieces (Pixie Stix)"),
 ("H19", "Cotton candy in a sealed tub, made by a confectioner, "
  "sold by a grocery.", "EXEMPT",
  "App. A: cotton candy not prepared by seller"),
 ("H20", "Strawberry licorice twists, 16 oz. Corn syrup, wheat "
  "flour, sugar.", "EXEMPT",
  "App. A note: licorice containing flour is exempt"),
]
