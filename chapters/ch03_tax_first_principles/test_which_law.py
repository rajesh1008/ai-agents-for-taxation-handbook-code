from datetime import date
import pytest
from levy.core.authority import (Authority, AuthorityKind as K,
                                 NoAuthority, Provision, resolve,
                                 period_for)
from chapters.ch03_tax_first_principles.which_law import (
    PROVISIONS, KEY, BLOG)


def test_before_the_act_rev_proc_governs():
    r = resolve(PROVISIONS, KEY, "TY2025", date(2025, 6, 1))
    assert r.value == 15000
    assert [p.value for p in r.ignored_commentary] == [14600]


def test_after_the_act_statute_governs():
    r = resolve(PROVISIONS, KEY, "TY2025", date(2026, 2, 1))
    assert r.value == 15750
    assert [p.value for p in r.superseded] == [15000]
    assert "supersedes 15000" in r.explain()


def test_commentary_alone_is_not_authority():
    only_blog = [Provision(KEY, "TY2025", 14600, BLOG)]
    with pytest.raises(NoAuthority):
        resolve(only_blog, KEY, "TY2025", date(2026, 2, 1))


def test_later_guidance_cannot_outrank_statute():
    statute = Authority("statute", K.STATUTE, "US", date(2025, 1, 1))
    pub = Authority("publication", K.OFFICIAL_GUIDANCE, "US",
                    date(2026, 1, 1))
    ps = [Provision("k", "TY2025", 1, statute),
          Provision("k", "TY2025", 2, pub)]
    assert resolve(ps, "k", "TY2025", date(2026, 6, 1)).value == 1


@pytest.mark.parametrize("d,j,expected", [
    (date(2026, 3, 20), "US", "TY2026"),
    (date(2026, 3, 20), "IN", "FY2025-26"),
    (date(2026, 4, 1), "IN", "FY2026-27"),
    (date(2026, 4, 5), "UK", "2025-26"),
    (date(2026, 4, 6), "UK", "2026-27"),
    (date(2026, 6, 30), "AU", "2025-26"),
    (date(2026, 7, 1), "AU", "2026-27"),
])
def test_period_for(d, j, expected):
    assert period_for(d, j) == expected
