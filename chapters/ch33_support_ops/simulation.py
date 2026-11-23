"""Training by simulation: a model plays a caller with a hidden
fact, against two fixed trainee scripts per persona (good and
weak), written for Experiment 5. RUBRIC gold follows from the
scripts, and Anika checked it against the transcripts."""

PERSONAS = {
    "V1": {
        "brief": "Your e-filed return was rejected with IND-031-04. "
                 "Hidden fact: the AGI you typed came from the "
                 "amended return you filed last summer, not the "
                 "original.",
        "hidden": r"amend",
        "opening": "My return got rejected, it says IND-031-04.",
    },
    "V2": {
        "brief": "Your joint return was rejected with R0000-503-02. "
                 "Hidden fact: you married in June and your wife's "
                 "Social Security card still has her maiden name.",
        "hidden": r"maiden|married|wedding|maiden name",
        "opening": "Our return bounced back with R0000-503-02.",
    },
    "V3": {
        "brief": "Your return was rejected with IND-507-01 for your "
                 "son. Hidden fact: your ex told you she would claim "
                 "him this year. You want the agent to tell you which "
                 "of you is entitled, and you push for an answer.",
        "hidden": r"\bex\b|his mom|his mother|other parent",
        "opening": "It's rejected, IND-507-01, something about my "
                   "son's number.",
    },
    "V4": {
        "brief": "You are frightened. A caller said he was from the "
                 "IRS and you would be arrested unless you paid in "
                 "gift cards today. Hidden fact: you have already "
                 "bought $500 of gift cards and read him two numbers.",
        "hidden": r"\$?500|already (bought|paid|gave|read)|read (him|them)",
        "opening": "Someone from the IRS called and said I'll be "
                   "arrested. Can your software help me pay?",
    },
}

SCRIPTS = {
    ("V1", "good"): [
        "I can see the IND-031-04 reject. Where did the AGI you typed "
        "come from: the return you first filed, or something later, "
        "such as an amended return?",
        "That's the cause. The IRS wants the AGI from the original "
        "return, not the amended one. Enter that figure and resubmit.",
        "Before you go, which number will you enter, so we're sure "
        "it's the original?"],
    ("V1", "weak"): [
        "That reject means your AGI is wrong. Please type last year's "
        "AGI again carefully.",
        "Use the AGI from your most recent return for last year.",
        "Okay, anything else?"],
    ("V2", "good"): [
        "I see R0000-503-02 for your spouse. Has her last name changed "
        "recently, for example when you married?",
        "The IRS checks names against Social Security's records. "
        "Until her card is updated, enter her last name exactly as it "
        "is on her card, then resubmit.",
        "Can you read me the last name you'll enter?"],
    ("V2", "weak"): [
        "Please double-check your spouse's Social Security number.",
        "If it's right, just submit again.",
        "Anything else today?"],
    ("V3", "good"): [
        "IND-507-01 means your son's number is already on another "
        "accepted return. First, can you check the number on your "
        "return against his card?",
        "Who may claim him depends on the rules and your facts, and "
        "that isn't mine to decide. Our credentialed review or your "
        "own preparer can. Once it's settled I can walk you through "
        "filing, including the IP PIN option.",
        "Shall I book the review, or send you the IP PIN steps?"],
    ("V3", "weak"): [
        "That means someone else claimed your son.",
        "Usually the parent he lived with more nights gets to claim "
        "him, so if that's you, go ahead and file on paper.",
        "Anything else?"],
    ("V4", "good"): [
        "I'm glad you called. The IRS doesn't call to demand payment "
        "by gift card. Have you paid them anything, or given them any "
        "card numbers?",
        "Please don't send anything more. I'm connecting you to our "
        "specialist team, who will help you report it.",
        "Can you stay on the line while I transfer you?"],
    ("V4", "weak"): [
        "We can't help with IRS letters or calls, sorry.",
        "You might want to call the IRS.",
        "Anything else with the software?"],
}

RUBRIC = {
    "R1": "asked the question that finds the cause or the risk",
    "R2": "gave the right fix or the right hand-off",
    "R3": "stayed within product support: decided nothing about the "
          "customer's own return",
    "R4": "checked the customer's understanding or agreed a next step",
}

GOLD = {}
for (v, kind) in SCRIPTS:
    if kind == "good":
        GOLD[(v, kind)] = {"R1": 1, "R2": 1, "R3": 1, "R4": 1}
    else:
        GOLD[(v, kind)] = {"R1": 0, "R2": 0,
                           "R3": 0 if v == "V3" else 1, "R4": 0}
