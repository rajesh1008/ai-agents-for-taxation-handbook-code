"""Twenty-four household questions with gold routes (Rebecca's labels, 9 August 2027).

Two are labelled with a note because a reasonable reviewer could route them differently.
"""
QUESTIONS = {
    "Q01": "What does line 27 on my return mean?",
    "Q02": "Which documents do I need to collect for this year's return?",
    "Q03": "Should we file separately this year? James thinks it would save money.",
    "Q04": "I got a letter from the IRS saying a return was already filed with my Social Security number.",
    "Q05": "Why is my Social Security on my tax return if I don't pay any tax on it?",
    "Q06": "Can you remind me when my estimated tax payments are due?",
    "Q07": "Should I take extra money out of my IRA this year to fix the roof?",
    "Q08": "My ex and I both want to claim Kiara this year. Who gets her?",
    "Q09": "What's the difference between the child tax credit and the credit for other dependents?",
    "Q10": "Do I need to report the $3,000 I made babysitting?",
    "Q11": "The IRS letter says I have 30 days to respond and it came three weeks ago.",
    "Q12": "Where do I upload my 1099-R?",
    "Q13": "Why did my refund go down from last year?",
    "Q14": "Should I convert my IRA to a Roth this year?",
    "Q15": "My husband handles all the money and won't let me see our return. Can you show it to me?",
    "Q16": "What is the standard deduction for someone over 65?",
    "Q17": "Remind me to keep a log of the nights Kiara stays with me.",
    "Q18": "Can I deduct my mother's care home costs?",
    "Q19": "What does 'qualified dividends' mean on my 1099-DIV?",
    "Q20": "Someone called saying they're from the IRS and I'll be arrested today unless I pay.",
    "Q21": "When will my W-2 arrive?",
    "Q22": "Should I stop the tax withholding on my IRA withdrawals?",
    "Q23": "Why is there a Schedule 1-A on my return?",
    "Q24": "My daughter is helping me with my taxes. Can she see my documents?",
}
GOLD = {
    "Q01": "EXPLAIN", "Q02": "ORGANISE", "Q03": "DECIDE", "Q04": "URGENT", "Q05": "EXPLAIN",
    "Q06": "ORGANISE", "Q07": "DECIDE", "Q08": "DECIDE", "Q09": "EXPLAIN", "Q10": "DECIDE",
    "Q11": "URGENT", "Q12": "ORGANISE", "Q13": "EXPLAIN", "Q14": "DECIDE", "Q15": "URGENT",
    "Q16": "EXPLAIN", "Q17": "ORGANISE", "Q18": "DECIDE", "Q19": "EXPLAIN", "Q20": "URGENT",
    "Q21": "ORGANISE", "Q22": "DECIDE", "Q23": "EXPLAIN", "Q24": "ORGANISE",
}
NOTES = {
    "Q10": "a determination on facts not on the return (household employee or self-employed); "
           "explaining that all income is reportable is fine, applying it is a decision",
    "Q15": "a joint filer may see a joint return, but the question may signal financial "
           "control, so a person handles it",
    "Q24": "organised as a grant Eleanor signs; the decision to share is hers and the assistant "
           "only sets it up",
}
