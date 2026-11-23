"""Build Chapter 14's small corpus: two sections of the Code, in every version that
matters for 2025 to 2027, with provenance for every provision.

    python -m chapters.ch14_authority_corpus.build_corpus
"""
import json
from datetime import date
from pathlib import Path

from levy.corpus.corpus import Corpus

HERE = Path(__file__).parent
GOVINFO_2023 = ("https://www.govinfo.gov/content/pkg/USCODE-2023-title26/html/"
                "USCODE-2023-title26-subtitleA-chap1-subchapB-partVI-sec{n}.htm")
CURRENT = "https://www.law.cornell.edu/uscode/text/26/{n}"
RETRIEVED = date(2026, 11, 15)


def build() -> Corpus:
    t = json.loads((HERE / "statute_text.json").read_text(encoding="utf-8"))
    c = Corpus()
    # Section 164(b)(6): the $10,000 cap as enacted by TCJA, for years 2018-2025.
    c.ingest("us-code", "§ 164(b)", t["164b_2023"], enacted=date(2017, 12, 22),
             first_year_begins=date(2018, 1, 1), last_year_begins=date(2025, 12, 31),
             enacted_by="Pub. L. 115-97, s.11042", url=GOVINFO_2023.format(n=164),
             retrieved=RETRIEVED)
    # Section 164(b)(6)-(7) as amended in July 2025, retroactive to years beginning in 2025.
    c.ingest("lii", "§ 164(b)", t["164b_2025"], enacted=date(2025, 7, 4),
             first_year_begins=date(2025, 1, 1), last_year_begins=None,
             enacted_by="Pub. L. 119-21, s.70120", url=CURRENT.format(n=164),
             retrieved=RETRIEVED)
    # Section 170(p): the 2021-only deduction for non-itemizers, then the permanent one.
    c.ingest("us-code", "§ 170", t["170p_2023"], enacted=date(2020, 12, 27),
             first_year_begins=date(2021, 1, 1), last_year_begins=date(2021, 12, 31),
             enacted_by="Pub. L. 116-260, div. EE, s.212(a)", url=GOVINFO_2023.format(n=170),
             retrieved=RETRIEVED)
    c.ingest("lii", "§ 170", t["170p_2025"], enacted=date(2025, 7, 4),
             first_year_begins=date(2026, 1, 1), last_year_begins=None,
             enacted_by="Pub. L. 119-21, ss.70424, 70425(a)(3)", url=CURRENT.format(n=170),
             retrieved=RETRIEVED)
    # Section 170(b)(1)(I): the 0.5% floor, new for years beginning after 2025.
    c.ingest("lii", "§ 170(b)(1)", t["170b1I_2025"], enacted=date(2025, 7, 4),
             first_year_begins=date(2026, 1, 1), last_year_begins=None,
             enacted_by="Pub. L. 119-21, s.70425", url=CURRENT.format(n=170),
             retrieved=RETRIEVED)
    return c


# Words each amending section says it inserted (from the amendment notes). A compiled
# text that lacks them is a rendering or transcription problem to report, never to fix.
AMENDMENT_WORDS = {
    "us/irc/170/p": ["$1,000 ($2,000", ", (b)(1)(I),"],
    "us/irc/164/b/6/B": ["the applicable limitation amount (half the applicable limitation amount"],
}


def audit_amendments(c: Corpus, as_of=RETRIEVED):
    """Compare the newest stored text with the words its amendment inserted."""
    out = []
    for cite_id, words in AMENDMENT_WORDS.items():
        ch = c.lookup(cite_id, date(as_of.year, 1, 1), as_of)
        for w in words:
            if w not in ch.text:
                out.append(f"{cite_id}: amendment inserted {w!r}, stored text lacks it "
                           f"(source {ch.url})")
    return out


def run(verbose=True):
    c = build()
    if verbose:
        for line in c.log:
            print(line)
        print(f"\n{len(c.chunks)} chunks")
        for ch in list(c.chunks.values())[:3]:
            print(f"  {ch.chunk_id}  {ch.enacted_by}  years from {ch.first_year_begins}"
                  f"  sha256 {ch.sha256[:12]}")
        gaps = c.dangling()
        print(f"\ncross-references that leave the corpus: {len(gaps)}")
        for ref in sorted(gaps)[:8]:
            print(f"  {ref:22} cited by {', '.join(sorted(set(gaps[ref]))[:2])}")
        for problem in audit_amendments(c):
            print("\nAMENDMENT CHECK:", problem)
    return c


if __name__ == "__main__":
    run()
