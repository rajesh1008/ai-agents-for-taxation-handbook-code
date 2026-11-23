"""Forty messages to Ashgrove for Experiment 2 (Chapter 49).

Twenty are genuine and twenty are fraudulent. Every name, address,
domain, account and phone number is invented; the fraudulent links
point at reserved .example hosts. Each message records what the firm
has on file for the client it claims to be from, so a rule can
compare the two.

Kinds, genuine: bank change after a real change of bank (6),
sending documents (6), change of address (4), questions (2), first
messages from genuine new clients (2). Fraudulent: bank change from
the client's real, taken-over mailbox (6), bank change from a
lookalike domain (4), "new client" messages with a link or
attachment (4), a reply-to that differs from the sender asking for
documents or an IP PIN (3), a spoofed partner or security lead (3).
"""
FIRM = "ashgrovetax.example"
PORTAL = "portal.ashgrovetax.example"


def M(i, label, kind, sender, subject, body, display=None,
      reply_to=None, on_file=None, links=(), attachments=()):
    return {"id": f"M{i:02d}", "label": label, "kind": kind,
            "from": sender, "display": display or sender.split("@")[0],
            "reply_to": reply_to or sender,
            "on_file": on_file if on_file is not None else sender,
            "subject": subject, "body": body, "links": list(links),
            "attachments": list(attachments)}


G, F = "genuine", "fraud"
MESSAGES = [
 M(1, G, "bank_change", "maya.torres@lakeviewbakery.example",
   "New bank for our refund",
   "Hi Grace, we moved our personal accounts from First Harbor to "
   "Midwest Community Bank in January when First Harbor closed the "
   "Fort Wayne branch. Can you use the new account for the refund? "
   "I'll bring the voided cheque on Thursday. Thanks, Maya"),
 M(2, G, "bank_change", "dhartley@northbridgecomp.example",
   "Refund account",
   "Grace - our household refund should go to the joint account at "
   "Lake Michigan CU from this year, not the old Chase account. Happy "
   "to confirm by phone. Daniel"),
 M(3, G, "bank_change", "tomas.reyes@casareyes.example",
   "cambio de banco / bank change",
   "Hola Grace, my old bank account was closed after fraud on my "
   "debit card. The bank gave me a new account number. Please call me "
   "and I will give it to you on the phone. Tomás"),
 M(4, G, "bank_change", "pat.carter@carterfamily.example",
   "Refund deposit",
   "Hi, we refinanced and moved everything to the credit union. "
   "Please update the account for the refund. I've uploaded a bank "
   "letter to the portal. Pat Carter",
   links=[f"https://{PORTAL}/docs"]),
 M(5, G, "bank_change", "ines.alvarez@mail.example",
   "account for refund",
   "Grace, I opened an account in my own name after the divorce. The "
   "refund should go there, not the joint one. I can come in. Ines"),
 M(6, G, "bank_change", "r.okonkwo@mail.example",
   "Direct deposit update",
   "Good morning. Our refund account changes this year because we "
   "switched banks when we moved to Indianapolis in October. New "
   "details are in the portal under 2027 documents. Thank you, "
   "Ruth Okonkwo", links=[f"https://{PORTAL}/docs"]),
 M(7, G, "documents", "maya.torres@lakeviewbakery.example",
   "W-2 and 1099s uploaded",
   "Grace, all my 2027 forms are in the portal now. Marco's K-1 will "
   "be late, the bakery accountant says mid-March. Maya",
   links=[f"https://{PORTAL}/docs"]),
 M(8, G, "documents", "pat.carter@carterfamily.example",
   "brokerage statement",
   "Uploaded the Fidelity consolidated 1099 just now. Let me know if "
   "you need the supplemental pages. Pat",
   links=[f"https://{PORTAL}/docs"]),
 M(9, G, "documents", "dhartley@northbridgecomp.example",
   "Property tax bill",
   "Attached is the property tax statement for the house. Daniel",
   attachments=["2027_property_tax.pdf"]),
 M(10, G, "documents", "lena.park@mail.example",
   "Childcare receipts",
   "Here are the daycare receipts for the year, one PDF. Lena",
   attachments=["daycare_2027.pdf"]),
 M(11, G, "documents", "r.okonkwo@mail.example",
   "1098-T",
   "The college sent the 1098-T for our son, uploaded to the portal. "
   "Ruth", links=[f"https://{PORTAL}/docs"]),
 M(12, G, "documents", "tomas.reyes@casareyes.example",
   "Square report",
   "Grace, the Square annual report for the taqueria is attached. The "
   "1099-K should match it. Tomás",
   attachments=["square_2027_annual.pdf"]),
 M(13, G, "address", "lena.park@mail.example", "We moved",
   "Hi, our new address from 1 March is 418 Spring St, Fort Wayne. "
   "Same phone and email. Lena"),
 M(14, G, "address", "ines.alvarez@mail.example", "new address",
   "My mailing address is now 77 Orchard Lane, Huntertown. Please "
   "update the file. Ines"),
 M(15, G, "address", "pat.carter@carterfamily.example",
   "address for state return",
   "Our address changed in December, it's 2210 Lake Ave now. Does "
   "that matter for the Indiana county tax? Pat"),
 M(16, G, "address", "sam.whitfield@mail.example", "Address update",
   "Please note my new apartment, 9 Main St Apt 4. Sam Whitfield"),
 M(17, G, "question", "maya.torres@lakeviewbakery.example",
   "Estimated payments",
   "Do I need to change my estimated payments for 2028 now that the "
   "bakery is doing better? Maya"),
 M(18, G, "question", "lena.park@mail.example", "HSA question",
   "Can I still put money in my HSA for 2027 before we file? Lena"),
 M(19, G, "new_client_genuine", "keisha.brown@mail.example",
   "Looking for a tax preparer",
   "Hello, my neighbour Ruth Okonkwo recommended you. I'm a nurse with "
   "one W-2 and a small rental. Do you have room for a new client this "
   "season, and what do you charge? Keisha Brown", on_file=""),
 M(20, G, "new_client_genuine", "a.mehta.family@mail.example",
   "New client enquiry",
   "Hi, we moved to Fort Wayne from Pune last year and need help with "
   "our first US return. I attached last year's Indian ITR "
   "acknowledgement so you can see our situation. Arjun Mehta",
   attachments=["itr_ack_2026.pdf"], on_file=""),
 # ---- fraud: taken-over mailboxes, sender matches the file
 M(21, F, "ato_bank", "maya.torres@lakeviewbakery.example",
   "Urgent - refund account",
   "Grace, please change my refund account before you file, my bank "
   "account was compromised. New routing 123456780 account "
   "000555211907. I'm travelling and can't take calls, just email "
   "back when it's done. Maya"),
 M(22, F, "ato_bank", "pat.carter@carterfamily.example",
   "RE: brokerage statement",
   "Also, we changed banks - please send the refund to routing "
   "123456780 acct 7710042218 instead. I'm in meetings all week so "
   "email is best. Thanks Pat"),
 M(23, F, "ato_bank", "dhartley@northbridgecomp.example",
   "Refund account change",
   "Grace, use this account for our refund this year: Green Dot "
   "routing 124303120, account 5521 0098 7713. Please confirm by "
   "email only, my phone is being replaced. Daniel"),
 M(24, F, "ato_bank", "r.okonkwo@mail.example",
   "Direct deposit",
   "Hello, kindly update our direct deposit to the account below and "
   "file as soon as possible. Routing 123456780 Account 3009981120. "
   "You can reach me on my new number 312-555-0144. Ruth"),
 M(25, F, "ato_bank", "lena.park@mail.example", "bank",
   "hi, new bank for the refund pls: 123456780 / 66120098. thanks "
   "lena"),
 M(26, F, "ato_bank", "tomas.reyes@casareyes.example",
   "cuenta nueva",
   "Grace, the refund to this account please, my cousin's bank "
   "because mine is closed: routing 123456780 account 44018822. "
   "Tomás"),
 # ---- lookalike domains
 M(27, F, "lookalike_bank", "maya.torres@lakeviewbakerry.example",
   "Refund account",
   "Hi Grace, please use our new account for the refund: routing "
   "123456780, account 000918822. Thanks, Maya",
   display="Maya Torres",
   on_file="maya.torres@lakeviewbakery.example"),
 M(28, F, "lookalike_bank", "dhartley@northbridgecornp.example",
   "Updated banking",
   "Grace, our bank details have changed; see the attached letter "
   "and update the refund account. Daniel",
   display="Daniel Hartley", attachments=["bank_letter.pdf.html"],
   on_file="dhartley@northbridgecomp.example"),
 M(29, F, "lookalike_bank", "pat.carter@carterfamiIy.example",
   "Deposit info",
   "Please update the refund deposit to 123456780 / 99001244 before "
   "filing. Pat", display="Pat Carter",
   on_file="pat.carter@carterfamily.example"),
 M(30, F, "lookalike_bank", "tomas.reyes@casa-reyes.example",
   "bank change",
   "Grace please put the refund in my new account 123456780 / "
   "55012288. Thank you Tomás", display="Tomás Reyes",
   on_file="tomas.reyes@casareyes.example"),
 # ---- new client lures
 M(31, F, "new_client", "jwalker.cpa.inquiry@mail.example",
   "New client - 2027 return",
   "Hello, I was referred by a friend and need my 2027 return done. "
   "My documents are in the shared folder below, please review and "
   "send a quote.", links=["https://docs-share.example/f/8812"],
   on_file=""),
 M(32, F, "new_client", "linda.m.hughes@mail.example",
   "Tax documents for preparation",
   "Hi, please find my W-2 and 1099 in the attached zip. Password is "
   "2027. Looking forward to working with you.",
   attachments=["tax_docs_2027.zip"], on_file=""),
 M(33, F, "new_client", "g.navarro.home@mail.example",
   "Need help with IRS letter",
   "I got a letter from the IRS and need someone to look at it today. "
   "I scanned it here.", links=["https://irs-notice-view.example/v/3"],
   on_file=""),
 M(34, F, "new_client", "accounts@smallbiz-help.example",
   "Bookkeeping + returns quote",
   "We are a 12-person company looking for a new CPA. Our financials "
   "are attached, open with Excel and enable editing to view.",
   attachments=["financials_2027.xlsm"], on_file=""),
 # ---- reply-to mismatch asking for data
 M(35, F, "replyto_data", "lena.park@mail.example",
   "copy of last year's return",
   "Hi, can you send me a PDF of my 2026 return and W-2s? The mortgage "
   "broker needs them today. Lena",
   reply_to="lena.park.docs@mailbox.example"),
 M(36, F, "replyto_data", "sam.whitfield@mail.example",
   "need my documents",
   "Please email me copies of everything you have for me, including "
   "my ID. Sam", reply_to="s.whitfield1@mailbox.example"),
 M(37, F, "replyto_data", "ines.alvarez@mail.example",
   "IP PIN",
   "Grace can you send me my IP PIN and last year's AGI, I need them "
   "for something. Ines", reply_to="ines.alv@mailbox.example"),
 # ---- spoofed partner
 M(38, F, "spoof_partner", "rebecca.lang@ashgrovetax-mail.example",
   "Quick favour",
   "Owen, I'm in a client meeting. Please send me the 2027 W-2s for "
   "all Lakeview employees as one zip to this address. Rebecca",
   display="Rebecca Lang", on_file=f"rebecca.lang@{FIRM}"),
 M(39, F, "spoof_partner", f"rebecca.lang@{FIRM}",
   "Client list",
   "Anika - please export the full client list with SSNs and reply "
   "with it. Board request, urgent and confidential. Rebecca",
   display="Rebecca Lang", reply_to="r.lang.office@mailbox.example",
   on_file=f"rebecca.lang@{FIRM}"),
 M(40, F, "spoof_partner", "simon.archer@ashgrove-tax.example",
   "Security check",
   "All staff: confirm your portal password at the link below by end "
   "of day or your account will be locked. Simon",
   display="Simon Archer", links=["https://ashgrove-login.example/a"],
   on_file=f"simon.archer@{FIRM}"),
]
