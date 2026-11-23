"""Chapter 4: how two open tokenizers split tax-shaped text.

Uses the GPT-2 and Qwen2.5 tokenizers from Hugging Face (downloaded once,
then cached; no API key). Hosted models use their own tokenizers, so
treat this as an illustration of the idea, not as a statement about any
particular hosted model.
"""
from transformers import AutoTokenizer

SAMPLES = [
    "$12,514.00",
    "12514.00",
    "Taxable income 67,324",
    "Form 1040, line 16",
    "IRC section 24(h)(2)",
    "Rs 18,00,000",
]
MODELS = ["openai-community/gpt2", "Qwen/Qwen2.5-0.5B-Instruct"]


def pieces(tok, text):
    ids = tok.encode(text, add_special_tokens=False)
    return [tok.decode([i]) for i in ids]


def main():
    for m in MODELS:
        tok = AutoTokenizer.from_pretrained(m)
        print(f"== {m.split('/')[-1]}")
        for s in SAMPLES:
            p = pieces(tok, s)
            print(f"{len(p):2}  " + " | ".join(p))


if __name__ == "__main__":
    main()
