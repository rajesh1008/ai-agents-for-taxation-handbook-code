from datetime import date

import pytest

from levy.core.money import D
from levy.corpus.cite import BadCite, find_all, parse
from levy.corpus.corpus import NotIngestible
from levy.corpus.provisions import cross_refs, split
from levy.corpus.sources import UnregisteredSource, may_quote_bare, may_store_text
from levy.corpus.versions import NoVersion
from levy.corpus.weight import weigh


def test_citation_forms_normalise_to_one_id():
    forms = ["26 U.S.C. § 164(b)(7)(A)(ii)", "IRC 164(b)(7)(A)(ii)", "§ 164(b)(7)(A)(ii)",
             "section 164(b)(7)(A)(ii)"]
    assert {parse(f).id for f in forms} == {"us/irc/164/b/7/A/ii"}


def test_other_instruments():
    assert parse("Treas. Reg. § 1.6662-4(d)(3)(iii)").id == "us/reg/1.6662-4/d/3/iii"
    assert parse("Rev. Proc. 2025-32").id == "us/revproc/2025-32"
    assert parse("Rev. Rul. 87-41").id == "us/revrul/1987-41"
    assert parse("s.393(2) of the Income-tax Act, 2025").id == "in/ita2025/393/2"
    assert parse("Article 138(1) of Council Directive 2006/112/EC").id == "eu/dir2006-112/art138/1"
    with pytest.raises(BadCite):
        parse("see the instructions")


def test_find_all_does_not_read_regulation_as_section_1():
    ids = [c.id for c in find_all("Treas. Reg. § 1.6662-4(d) and § 164(b)(6).")]
    assert ids == ["us/reg/1.6662-4/d", "us/irc/164/b/6"]


def test_parent_and_contains():
    c = parse("§ 164(b)(7)(A)(ii)")
    assert c.parent().id == "us/irc/164/b/7/A"
    assert parse("§ 164(b)").contains(c) and not parse("§ 164(a)").contains(c)


def test_split_handles_roman_and_letter_ambiguity():
    text = "(h) Eighth. (i) Ninth subsection. (1) Para (A) Sub (i) Clause one (ii) Clause two"
    ids = [p.cite.id for p in split(parse("§ 999"), text)]
    assert ids == ["us/irc/999/h", "us/irc/999/i", "us/irc/999/i/1", "us/irc/999/i/1/A",
                   "us/irc/999/i/1/A/i", "us/irc/999/i/1/A/ii"]


def test_relative_cross_references_resolve_against_context():
    ctx = parse("§ 164(b)(6)(B)")
    text = ("taken into account under paragraphs (1), (2), and (3) of subsection (a) and "
            "paragraph (5) of this subsection, under section 911, 931, or 933")
    assert cross_refs(ctx, text) == ["us/irc/164/a/1", "us/irc/164/a/2", "us/irc/164/a/3",
                                     "us/irc/164/b/5", "us/irc/911", "us/irc/931",
                                     "us/irc/933"]


def test_list_stops_at_new_provision_marker():
    ctx = parse("§ 164(b)(6)")
    assert cross_refs(ctx, "under subsection (a)(1), and (B) the aggregate") == \
        ["us/irc/164/a/1"]


def test_sources_and_licences():
    assert may_store_text("us-code") and may_quote_bare("uk-leg")
    assert may_store_text("in-act-2025") and not may_quote_bare("in-act-2025")
    assert not may_store_text("treatise") and not may_store_text("forum")
    with pytest.raises(UnregisteredSource):
        may_store_text("someone-elses-blog")


def test_weight_follows_the_regulation():
    today = date(2026, 11, 16)
    assert not weigh("publication", date(2026, 1, 1), today).is_authority
    assert not weigh("treatise", date(2026, 1, 1), today).is_authority
    assert not weigh("gcm", date(1979, 1, 1), today).is_authority
    old, new = weigh("plr", date(2012, 5, 1), today), weigh("plr", date(2024, 5, 1), today)
    assert old.type_rank > new.type_rank > weigh("rev_rul", date(2004, 1, 1), today).type_rank
    assert not weigh("rev_rul", date(2004, 1, 1), today, revoked=True).is_authority


@pytest.fixture(scope="module")
def corpus():
    from chapters.ch14_authority_corpus.build_corpus import build
    return build()


def test_every_chunk_has_provenance(corpus):
    for ch in corpus.chunks.values():
        assert ch.url and ch.retrieved and len(ch.sha256) == 64 and ch.enacted_by
        assert ch.chunk_id.startswith(ch.cite_id + "@")


def test_two_clocks(corpus):
    from chapters.ch14_authority_corpus.two_clocks import salt_cap
    assert salt_cap(corpus, 2025, date(2025, 6, 1))[0] == D(10000)
    assert salt_cap(corpus, 2025, date(2025, 7, 5))[0] == D(40000)
    assert salt_cap(corpus, 2026, date(2026, 11, 16))[0] == D(40400)
    assert salt_cap(corpus, 2027, date(2026, 11, 16))[0] == D("40804.00")
    assert salt_cap(corpus, 2030, date(2026, 11, 16))[0] == D(10000)
    with pytest.raises(NoVersion):          # pre-July-2025 law: no cap after 2025
        corpus.lookup("us/irc/164/b/6/B", date(2026, 1, 1), date(2025, 6, 1))


def test_carters_daf_answers():
    from chapters.ch14_authority_corpus.carters_daf import run
    stale, now = run(verbose=False)
    assert stale["tax_saved"] == D("48.00")
    assert now["tax_saved"] == D("1446.72")
    assert now["with_daf"][0] == D(39678) and now["without"][0] == D("33650.00")


def test_excluded_source_cannot_be_ingested(corpus):
    with pytest.raises(NotIngestible):
        corpus.ingest("forum", "§ 164(b)", "(6) whatever", enacted=date(2026, 1, 1),
                      first_year_begins=date(2026, 1, 1), last_year_begins=None,
                      enacted_by="n/a", url="n/a", retrieved=date(2026, 11, 15))


def test_amendment_audit_flags_missing_dollar_sign(corpus):
    from chapters.ch14_authority_corpus.build_corpus import audit_amendments
    problems = audit_amendments(corpus)
    assert len(problems) == 1 and "us/irc/170/p" in problems[0]


def test_experiment_replays_from_cache():
    from chapters.ch14_authority_corpus.ask_corpus import run
    r = run(backend="replay", verbose=False)
    assert r["closed"][0] == 3 and r["grounded"][0] == 10
