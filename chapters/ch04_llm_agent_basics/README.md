# Chapter 4: LLMs and agents from first principles

| Script | Needs API key | What it does |
|---|---|---|
| tokens.py | no | how two open tokenizers split tax text |
| sampling.py | no | temperature on illustrative logits |
| lab.py | yes (cached) | Exp 1 addition, Exp 2 Tax Table, Exp 3 tool |
| thinking_lab.py | yes (cached) | Exp 4 thinking budget |
| one_trace.py | yes | records one agent-loop transcript |

Results used in the book are in `expected_output/`.
`levy/agents/autonomy.py` holds the autonomy gate; tests are in
`test_ch04.py`.
