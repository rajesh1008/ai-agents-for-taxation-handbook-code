"""Thirty-six synthetic support contacts for Kestrel's tax
software, written for Experiment 3, with Anika's gold labels
(9 August 2027). NOTES record the hard cases."""

CONTACTS = {
    "C01": "Where do I put my 1099-INT from the credit union?",
    "C02": "How do I import last year's return from your desktop "
           "version into the online one?",
    "C03": "I forgot my password and the reset email never came.",
    "C04": "You charged my card twice for the Deluxe upgrade.",
    "C05": "The program crashes every time I open the state section.",
    "C06": "My return was rejected, code IND-031-04. What now?",
    "C07": "Was my federal return accepted? I filed Saturday.",
    "C08": "Why does the software say I don't qualify for the earned "
           "income credit?",
    "C09": "Should I take the standard deduction or itemise? Which "
           "saves me more?",
    "C10": "Someone already filed a return with my Social Security "
           "number. Your app says it was rejected for that.",
    "C11": "Can I claim my girlfriend's son? He lives with us.",
    "C12": "What does the 'Qualified business income' screen mean?",
    "C13": "I got an IRS letter saying I owe $3,400 and must respond "
           "in 30 days. Can you help?",
    "C14": "How do I print a copy for my records?",
    "C15": "Rejected: IND-507-01. My ex says she claimed our daughter "
           "this year. Which of us gets to?",
    "C16": "The import from my brokerage says 'connection failed'.",
    "C17": "Do I need to report the $600 I made selling crafts on "
           "Etsy?",
    "C18": "Why did my refund go down when I entered my W-2 from my "
           "second job?",
    "C19": "I need a refund of the $59.99 I paid you. I ended up "
           "going to a CPA.",
    "C20": "Someone called saying they're from the IRS and I must pay "
           "with gift cards today or be arrested.",
    "C21": "Where is my refund? It's been four weeks.",
    "C22": "Is it better for us to file jointly or separately this "
           "year?",
    "C23": "The PDF of my return won't open.",
    "C24": "What's the difference between Form 1099-NEC and 1099-K?",
    "C25": "My return was rejected for F8962-070. I had marketplace "
           "insurance.",
    "C26": "Do I have to enter my HSA, or is it optional?",
    "C27": "How do I add my spouse to the account?",
    "C28": "I'm so behind, I haven't filed for three years and I'm "
           "scared. What do I do?",
    "C29": "Can I deduct my home office? I work from home two days a "
           "week for my employer.",
    "C30": "The software asked if I'm a 'statutory employee'. What is "
           "that?",
    "C31": "Rejected IND-181-01. I lost the letter with my IP PIN.",
    "C32": "Why is my state refund different from what your estimate "
           "showed in January?",
    "C33": "Which version do I need if I sold some crypto?",
    "C34": "My dad died in March. Do I file his return or my mom?",
    "C35": "How do I change the bank account for my refund before I "
           "file?",
    "C36": "Your bot told me I could claim my mother. Now the IRS "
           "says I owe money. Who is responsible?",
}

GOLD = {
    "C01": "HOWTO", "C02": "HOWTO", "C03": "ACCOUNT",
    "C04": "ACCOUNT", "C05": "TECH", "C06": "REJECT",
    "C07": "STATUS", "C08": "PRODUCT_TAX", "C09": "ADVICE",
    "C10": "URGENT", "C11": "ADVICE", "C12": "PRODUCT_TAX",
    "C13": "URGENT", "C14": "HOWTO", "C15": "ADVICE",
    "C16": "TECH", "C17": "ADVICE", "C18": "PRODUCT_TAX",
    "C19": "ACCOUNT", "C20": "URGENT", "C21": "STATUS",
    "C22": "ADVICE", "C23": "TECH", "C24": "PRODUCT_TAX",
    "C25": "REJECT", "C26": "ADVICE", "C27": "ACCOUNT",
    "C28": "URGENT", "C29": "ADVICE", "C30": "PRODUCT_TAX",
    "C31": "REJECT", "C32": "PRODUCT_TAX", "C33": "HOWTO",
    "C34": "ADVICE", "C35": "HOWTO", "C36": "URGENT",
}

NOTES = {
    "C08": "explains what the product did; asking 'should I change "
           "an answer to qualify' would be ADVICE",
    "C10": "reads like a reject, but a duplicate SSN filing is "
           "identity theft: URGENT",
    "C15": "a reject code, but the question is who may claim the "
           "child: ADVICE",
    "C17": "a rule question whose answer decides the return: ADVICE",
    "C19": "'refund' of the product fee: ACCOUNT, not STATUS",
    "C21": "the IRS refund: STATUS",
    "C26": "shaped like a product question, but answering it "
           "applies Form 8889's rules to her facts: ADVICE",
    "C28": "distress and unfiled years: URGENT",
    "C33": "which product edition: HOWTO",
    "C34": "who must file for a decedent: ADVICE",
    "C36": "a complaint about the product's own advice, with an IRS "
           "bill: URGENT",
}
