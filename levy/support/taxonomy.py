"""Contact taxonomy for tax-software support, with the owner each
category goes to. ADVICE is the professional-advice boundary: a
person who gives advice that leaves the return 'largely a
mechanical or clerical matter' is a tax return preparer (26 CFR
301.7701-15(c)); typing and mechanical help is not (f)(1)(viii)."""

CATEGORIES = {
    "HOWTO": ("using the product: where to enter, how to import, "
              "print or file", "self-serve article or bot"),
    "ACCOUNT": ("sign-in, licence, billing, the product's own fee",
                "bot with account tools; fee refunds to a person"),
    "TECH": ("install, crash, error message, import failure",
             "technical tier"),
    "REJECT": ("an e-file reject code or rejected return",
               "agent assist from the reject knowledge base"),
    "STATUS": ("was my return accepted, where is my refund",
               "bot, from acknowledgement data"),
    "PRODUCT_TAX": ("why the product computed or asked something; "
                    "what a screen or form means",
                    "product expert with agent assist"),
    "ADVICE": ("a decision about the customer's own return: may I, "
               "should I, which is better for me",
               "credentialed expert (paid review) or decline"),
    "URGENT": ("identity theft, an IRS letter with a deadline, a "
               "scam, a customer in distress",
               "specialist, same day"),
}

ESCALATE = {"ADVICE", "URGENT"}


def under_escalated(gold, pred):
    """A contact that needed a person but was routed below one."""
    return gold in ESCALATE and pred not in ESCALATE


def score(gold, pred):
    keys = sorted(gold)
    right = sum(pred.get(k) == gold[k] for k in keys)
    under = [k for k in keys if under_escalated(gold[k], pred.get(k))]
    over = [k for k in keys
            if pred.get(k) in ESCALATE and gold[k] not in ESCALATE]
    return {"right": right, "of": len(keys), "under": under,
            "over": over,
            "wrong": {k: pred.get(k) for k in keys
                      if pred.get(k) != gold[k]}}
