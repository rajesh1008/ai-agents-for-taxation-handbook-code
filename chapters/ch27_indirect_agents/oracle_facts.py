"""Facts for the 36 gold items, entered by hand from the
descriptions. Used by tests: the engine fed these facts must
reproduce every bulletin verdict. Fields not listed default to the
values in BASE (an ordinary unheated grocery item, no utensils)."""
BASE = dict(ingested_by_humans=True, alcoholic=False, tobacco=False,
            otc_drug=False, supplement_facts_label=False,
            liquid_beverage=False, sweetened=False,
            milk_or_substitute=False, juice_over_50pct=False,
            bars_drops_pieces=False, flour_on_label=False,
            requires_refrigeration=False, bakery_item=False,
            heated_by_seller=False, utensils_by_seller=False,
            mixed_by_seller=False, sold_by_weight_unheated=False)
SWEET_PIECES = dict(sweetened=True, bars_drops_pieces=True)
DIFF = {
 "T01": dict(SWEET_PIECES, flour_on_label=True),
 "T02": SWEET_PIECES,
 "T03": dict(SWEET_PIECES, flour_on_label=True),
 "T04": SWEET_PIECES,
 "T05": SWEET_PIECES,
 "T06": dict(bars_drops_pieces=True),
 "T07": SWEET_PIECES,
 "T08": dict(bars_drops_pieces=True),
 "T09": dict(SWEET_PIECES, requires_refrigeration=True),
 "T10": SWEET_PIECES,
 "T11": SWEET_PIECES,
 "T12": dict(sweetened=True),
 "T13": SWEET_PIECES,
 "T14": dict(bars_drops_pieces=True),
 "T15": dict(liquid_beverage=True, sweetened=True),
 "T16": dict(liquid_beverage=True, juice_over_50pct=True,
             requires_refrigeration=True),
 "T17": dict(liquid_beverage=True, sweetened=True,
             milk_or_substitute=True, requires_refrigeration=True),
 "T18": dict(liquid_beverage=True, sweetened=True),
 "T19": dict(liquid_beverage=True),
 "T20": dict(sweetened=True),
 "T21": dict(supplement_facts_label=True, bars_drops_pieces=True),
 "T22": dict(supplement_facts_label=True, bars_drops_pieces=True),
 "T23": dict(otc_drug=True, sweetened=True, bars_drops_pieces=True),
 "T24": dict(ingested_by_humans=False),
 "T25": dict(ingested_by_humans=False),
 "T26": dict(mixed_by_seller=True, sold_by_weight_unheated=True,
             requires_refrigeration=True),
 "T27": dict(heated_by_seller=True),
 "T28": dict(mixed_by_seller=True),
 "T29": dict(bakery_item=True, sweetened=True, mixed_by_seller=True),
 "T30": dict(bakery_item=True, sweetened=True, heated_by_seller=True,
             mixed_by_seller=True),
 "T31": dict(bakery_item=True, sweetened=True, utensils_by_seller=True,
             mixed_by_seller=True),
 "T32": {},
 "T33": SWEET_PIECES,
 "T34": dict(bars_drops_pieces=True),
 "T35": SWEET_PIECES,
 "T36": dict(sweetened=True, requires_refrigeration=True),
}


def oracle(tid):
    return dict(BASE, **DIFF[tid])

DIFF.update({
 "H01": SWEET_PIECES, "H02": SWEET_PIECES, "H03": SWEET_PIECES,
 "H04": SWEET_PIECES, "H05": SWEET_PIECES, "H06": SWEET_PIECES,
 "H07": SWEET_PIECES, "H08": SWEET_PIECES, "H09": SWEET_PIECES,
 "H10": dict(sweetened=True, requires_refrigeration=True),
 "H11": dict(sweetened=True, requires_refrigeration=True),
 "H12": dict(bars_drops_pieces=True, flour_on_label=True),
 "H13": dict(sweetened=True),
 "H14": dict(sweetened=True),
 "H15": dict(sweetened=True),
 "H16": dict(sweetened=True),
 "H17": {},
 "H18": dict(sweetened=True),
 "H19": dict(sweetened=True),
 "H20": dict(SWEET_PIECES, flour_on_label=True),
})
