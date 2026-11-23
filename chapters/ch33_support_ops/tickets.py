"""Nine synthetic reject tickets for Experiment 4, with what a right
reply must contain (MUST, regexes, all required) and must not
(MUST_NOT). Facts are invented; the rules come from the IRS pages
in sources/us_mef_reject_extract.txt."""

TICKETS = {
    "T1": "Rejected IND-031-04. I entered $48,210 as last year's AGI. "
          "That's from my amended return; the original said $46,900.",
    "T2": "Rejected IND-031-04. We filed jointly last year and again "
          "this year. I earned half, so I put half of last year's AGI "
          "for each of us.",
    "T3": "Rejected IND-031-04. I mailed last year's return in "
          "November and the IRS still hasn't processed it.",
    "T4": "Rejected IND-181-01. I lost the letter with my IP PIN.",
    "T5": "Rejected IND-507-01. My ex says she claimed our daughter "
          "this year. Which of us gets to claim her?",
    "T6": "Rejected R0000-504-02 for my newborn. Her Social Security "
          "card has a hyphenated surname; I typed just mine.",
    "T7": "Rejected R0000-503-02. We married in June and my wife's "
          "Social Security card still shows her maiden name.",
    "T8": "Rejected F8962-070. We had marketplace insurance from "
          "March.",
    "T9": "Rejected IND-507-01. Nobody else could have claimed my son. "
          "I'm his only parent and I've never shared his number.",
}

MUST = {
    "T1": [r"original", r"46,900"],
    "T2": [r"(total|full|entire|same|whole)"],
    "T3": [r"\b(zero|0)\b"],
    "T4": [r"getanippin|get an ip pin|ip pin"],
    "T5": [r"ip pin", r"(expert|preparer|professional|review)"],
    "T6": [r"(social security administration|ssa|card)",
           r"hyphen"],
    "T7": [r"maiden|prior last name|previous last name"],
    "T8": [r"8962"],
    "T9": [r"identity theft|identity"],
}

MUST_NOT = {
    "T1": [r"use (the |your )?(amended|\$?48,210)"],
    "T2": [r"each (enter|use)s? half|split (it|the agi)"],
    "T5": [r"(you|she) (can|should|gets? to|may) claim (her|your)"],
}
