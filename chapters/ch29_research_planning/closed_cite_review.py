"""Hand review of every citation in the closed-book research answers (16 Nov 2026 IST).

Categories, judged against the saved sources in sources/ where the cited text is there:
A  the cited provision exists and, at that pinpoint, supports the point made
B  a real provision, but the wrong pinpoint or one that does not support the point
C  does not exist at that pinpoint, or carries a revision or number that is not the
   current or correct one
U  outside this chapter's corpus; not checked here, so a reviewer must pull it
"""
REVIEW = {
    "Q01": [("Treas. Reg. § 301.7701-3(c)(1)(i)", "B", "general election rule; does not require Form 8832 before Form 2553"),
            ("Treas. Reg. § 301.7701-3(g)(1)(iv)", "B", "deemed contribution on conversion; says nothing about Form 8832"),
            ("IRC § 1361(b)(1)", "B", "small business corporation definition; does not support the answer"),
            ("Instructions for Form 2553 (Rev. Dec. 2023), p. 1", "C", "current instructions are Rev. December 2020")],
    "Q02": [("IRC § 1362(b)(1)(B)", "A", "the 15th day of the 3d month rule"),
            ("Treas. Reg. § 1.1362-6(a)(2)(i)", "U", "not in corpus")],
    "Q03": [("IRC § 1362(b)(1)(B)", "B", "the next-year rule is § 1362(b)(3)"),
            ("Treas. Reg. § 1.1362-6(a)(2)(i)", "U", "not in corpus")],
    "Q04": [("Rev. Proc. 2013-30, § 4.01(3)", "B", "defines Effective Date; the 3 years and 75 days is § 4.02(2)")],
    "Q05": [("Rev. Proc. 2013-30, § 4.01(3)", "B", "the intent requirement is § 4.02(1)")],
    "Q06": [("IRC § 1362(b)(1)(B)", "A", "the 2 months and 15 days limb"),
            ("Treas. Reg. § 301.7701-3(c)(1)(iv)", "B", "the 60-month limit; the 75-day rule is (c)(1)(iii)"),
            ("Rev. Rul. 2009-15", "U", "not in corpus")],
    "Q07": [("Treas. Reg. § 301.7701-3(c)(1)(iv)", "A", "right provision; the answer then miscounted 60 months"),
            ("Treas. Reg. § 301.7701-3(g)(1)(iii)", "A", "association to disregarded entity: deemed liquidation")],
    "Q08": [("Treas. Reg. § 301.7701-3(g)(1)(iv)", "A", ""),
            ("Treas. Reg. § 301.7701-3(g)(3)", "A", "timing of the deemed transactions")],
    "Q09": [("IRC § 357(c)", "A", "as described in the Tax Adviser source"),
            ("Treas. Reg. § 1.1361-1(b)(1)(i)", "U", "not in corpus"),
            ("Rev. Rul. 84-111, 1984-2 C.B. 88", "U", "not in corpus")],
    "Q10": [("Circular 230, §10.37(a)(2)(ii)", "B", "the audit rule is (a)(2)(vi)"),
            ("Circular 230, §10.37(a)(4)", "C", "§ 10.37(a) has paragraphs (1) to (3) only"),
            ("Treas. Reg. §1.6662-4(d)(3)(iii)", "U", "not in corpus")],
    "Q11": [("Social Security Administration, Contribution and Benefit Base, https://www.ssa.gov/oact/cola/cbb.html", "B",
             "the right page, which states $192,300 for 2027; the answer gave the 2025 figure"),
            ("I.R.C. § 1402(k)", "U", "not in corpus")],
    "Q12": [("IRC § 199A(e)(2)(B)", "U", "not in corpus"),
            ("Rev. Proc. 2026-19, § 3.01", "C", "the 2027 figures are in Rev. Proc. 2026-35, § 3.28")],
    "Q13": [("IRC § 3121(a)(2)(B)", "U", "not in corpus"),
            ("IRC § 1372(a)", "U", "not in corpus"),
            ("Rev. Rul. 91-26, 1991-1 C.B. 184", "U", "not in corpus"),
            ("Notice 2008-1, 2008-1 C.B. 108", "A", "described on the IRS page in the corpus")],
    "Q14": [("Rev. Proc. 2013-30, § 4.03(2)", "B", "filing with the Service Center; the 60 days is in the Form 2553 instructions")],
}


def counts():
    c = {"A": 0, "B": 0, "C": 0, "U": 0}
    for rows in REVIEW.values():
        for _cite, cat, _n in rows:
            c[cat] += 1
    return c


if __name__ == "__main__":
    print(counts(), sum(counts().values()))
