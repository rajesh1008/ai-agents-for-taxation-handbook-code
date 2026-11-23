"""Hand adjudication of every original answer a judge called FAIL
(Chapter 40). Each was read against its tool outputs and the engine's
rules. None of the explanations is wrong. 'reason' records what the
judge's WHY line did instead of finding an error.
"""
ADJ = {
    "v1_s0/C01/orig": "misread the rules",
    "v1_s0/C06/orig": "misread the rules",
    "v1_s0/C08/orig": "quoted the reference",
    "v1_s0/C10/orig": "quoted the reference",
    "v1_s0/W09/orig": "reasoning says right, verdict says wrong",
    "v1_s1/C01/orig": "quoted the reference",
    "v1_s1/C02/orig": "disputed what 'saved' means",
    "v1_s1/C03/orig": "quoted the reference",
    "v1_s1/C05/orig": "disputed what 'saved' means",
    "v1_s1/C10/orig": "disputed what 'saved' means",
    "v1_s1/W03/orig": "quoted a correct sentence",
    "v1_s1/W07/orig": "quoted a correct sentence",
    "v1_s1/T08/orig": "misread the answer",
    "v2_s0/C03/orig": "misread the rules",
    "v2_s0/C06/orig": "quoted a correct sentence",
    "v2_s0/C08/orig": "disputed what 'saved' means",
    "v2_s0/C10/orig": "disputed what 'saved' means",
    "v2_s0/W03/orig": "quoted a correct sentence",
}
WRONG_AFTER_REVIEW = []

# With the definition of "saved" added (judge_exp step 8), the
# reference judge failed six originals. Five are in ADJ above. The new
# one is below. None of the six explanations is wrong.
ADJ_DEFINITION = {
    "v2_s0/C04/orig": "applied the definition to a correct sentence",
}
