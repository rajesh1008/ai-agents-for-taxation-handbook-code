import pytest
from chapters.ch04_llm_agent_basics.tokens import pieces

tr = pytest.importorskip("transformers")


@pytest.fixture(scope="module")
def gpt2():
    try:
        return tr.AutoTokenizer.from_pretrained("openai-community/gpt2")
    except Exception:
        pytest.skip("gpt2 tokenizer not available offline")


def test_pieces_round_trip(gpt2):
    s = "Taxable income 67,324"
    assert "".join(pieces(gpt2, s)) == s


def test_numbers_split_into_several_tokens(gpt2):
    assert len(pieces(gpt2, "$12,514.00")) > 1
