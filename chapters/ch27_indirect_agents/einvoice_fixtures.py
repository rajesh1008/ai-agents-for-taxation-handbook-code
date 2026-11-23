"""Twelve Northbridge GmbH (Stuttgart) invoices as EN 16931
semantic dicts. Synthetic. Four clean; eight carry one planted
breach each. `planted` names the rule the change was meant to break.
"""
import copy
from decimal import Decimal as D

SELLER = {"BT-24": "urn:cen.eu:en16931:2017", "BT-5": "EUR",
          "BT-27": "Northbridge GmbH", "BT-31": "DE298711452"}


def domestic(no="NB-2027-0311"):
    return dict(SELLER, **{
        "BT-1": no, "BT-2": "2027-03-11",
        "BT-44": "Kessler Maschinenbau GmbH", "BT-48": "DE145590218",
        "BG-25": [
            {"BT-126": "1", "BT-131": "8400.00", "BT-151": "S",
             "BT-152": "19"},
            {"BT-126": "2", "BT-131": "1234.56", "BT-151": "S",
             "BT-152": "19"}],
        "BG-23": [{"BT-116": "9634.56", "BT-117": "1830.57",
                   "BT-118": "S", "BT-119": "19"}],
        "BT-106": "9634.56", "BT-107": "0", "BT-108": "0",
        "BT-109": "9634.56", "BT-110": "1830.57",
        "BT-112": "11465.13", "BT-113": "0", "BT-114": "0",
        "BT-115": "11465.13"})


def domestic_freight(no="NB-2027-0312"):
    inv = domestic(no)
    inv["BG-20"] = [{"BT-92": "500.00", "BT-95": "S", "BT-96": "19"}]
    inv["BG-21"] = [{"BT-99": "180.00", "BT-102": "S", "BT-103": "19"}]
    inv["BT-107"], inv["BT-108"] = "500.00", "180.00"
    inv["BT-109"] = "9314.56"
    inv["BG-23"] = [{"BT-116": "9314.56", "BT-117": "1769.77",
                     "BT-118": "S", "BT-119": "19"}]
    inv["BT-110"], inv["BT-112"] = "1769.77", "11084.33"
    inv["BT-115"] = "11084.33"
    return inv


def intra(no="NB-2027-0315"):
    return dict(SELLER, **{
        "BT-1": no, "BT-2": "2027-03-12", "BT-72": "2027-03-10",
        "BT-80": "FR", "BT-44": "Rhône Intégration SAS",
        "BT-48": "FR40303265045",
        "BG-25": [{"BT-126": "1", "BT-131": "26500.00",
                   "BT-151": "K", "BT-152": "0"}],
        "BG-23": [{"BT-116": "26500.00", "BT-117": "0.00",
                   "BT-118": "K", "BT-119": "0",
                   "BT-121": "VATEX-EU-IC"}],
        "BT-106": "26500.00", "BT-107": "0", "BT-108": "0",
        "BT-109": "26500.00", "BT-110": "0.00",
        "BT-112": "26500.00", "BT-113": "0", "BT-114": "0",
        "BT-115": "26500.00"})


def reverse(no="NB-2027-0318"):
    return dict(SELLER, **{
        "BT-1": no, "BT-2": "2027-03-15",
        "BT-44": "Van Dijk Verpakking BV", "BT-48": "NL853746332B01",
        "BG-25": [{"BT-126": "1", "BT-131": "7200.00",
                   "BT-151": "AE", "BT-152": "0"}],
        "BG-23": [{"BT-116": "7200.00", "BT-117": "0.00",
                   "BT-118": "AE", "BT-119": "0",
                   "BT-121": "VATEX-EU-AE"}],
        "BT-106": "7200.00", "BT-107": "0", "BT-108": "0",
        "BT-109": "7200.00", "BT-110": "0.00",
        "BT-112": "7200.00", "BT-113": "0", "BT-114": "0",
        "BT-115": "7200.00"})


def _mut(base, fn):
    inv = copy.deepcopy(base)
    fn(inv)
    return inv


def _set(path, value):
    def f(inv):
        obj = inv
        for p in path[:-1]:
            obj = obj[p]
        if value is None:
            obj.pop(path[-1], None)
        else:
            obj[path[-1]] = value
    return f


INVOICES = [
 ("E01", domestic(), None),
 ("E02", domestic_freight(), None),
 ("E03", intra(), None),
 ("E04", reverse(), None),
 ("E05", _mut(domestic("NB-2027-0320"), _set(["BT-112"], "11466.13")),
  "BR-CO-15"),
 ("E06", _mut(domestic("NB-2027-0321"), lambda i: (
     i["BG-23"][0].update({"BT-117": "1830.56"}),
     i.update({"BT-110": "1830.56", "BT-112": "11465.12",
               "BT-115": "11465.12"}))), "BR-CO-17"),
 ("E07", _mut(domestic_freight("NB-2027-0322"), lambda i: (
     i["BG-23"][0].update({"BT-116": "9134.56", "BT-117": "1735.57"}),
     i.update({"BT-110": "1735.57", "BT-112": "11050.13",
               "BT-115": "11050.13"}))), "BR-S-08"),
 ("E08", _mut(intra("NB-2027-0323"), _set(["BT-80"], None)),
  "BR-IC-12"),
 ("E09", _mut(intra("NB-2027-0324"),
              _set(["BG-23", 0, "BT-121"], None)), "BR-IC-10"),
 ("E10", _mut(reverse("NB-2027-0325"),
              _set(["BG-25", 0, "BT-152"], "19")), "BR-AE-05"),
 ("E11", _mut(intra("NB-2027-0326"), _set(["BT-48"], "40303265045")),
  "BR-CO-09"),
 ("E12", _mut(domestic("NB-2027-0327"), _set(["BT-106"], "9643.56")),
  "BR-CO-10"),
]
