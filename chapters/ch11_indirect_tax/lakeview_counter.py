"""A Saturday basket at Lakeview's counter (Indiana, 7%): what is food, what is prepared food.

Run from code/:  python -m chapters.ch11_indirect_tax.lakeview_counter
"""
from levy.core.money import D, ZERO, cents
from levy.indirect.salestax import Line, determine, STATE_RATE

BASKET = [
    Line("Sourdough loaf", D("7.50"), "bakery_item"),
    Line("Six croissants, boxed", D("18.00"), "bakery_item"),
    Line("Latte (hot)", D("4.75"), "hot_beverage"),
    Line("Turkey sandwich, made to order", D("9.50"), "prepared_food"),
    Line("Slice of carrot cake, plated with a fork", D("5.25"), "bakery_item", utensils=True),
    Line("Lakeview tote bag", D("12.00"), "tpp"),
]


def run(verbose=True):
    rows, taxable_total = [], ZERO
    for line in BASKET:
        d = determine(line, "IN", {"IN"}, store_state="IN")
        if d.taxable:
            taxable_total += line.amount
        rows.append((line, d))
    tax = cents(taxable_total * STATE_RATE["IN"])      # computed on the invoice total
    total = sum((l.amount for l in BASKET), ZERO) + tax
    if verbose:
        for line, d in rows:
            print(f"  {line.description:<42}{line.amount:>7}  {'TAX ' if d.taxable else 'free'}"
                  f"  {d.reason}")
        print(f"  taxable {taxable_total}  sales tax 7% {tax}  total {total}")
    return taxable_total, tax, total


if __name__ == "__main__":
    run()
