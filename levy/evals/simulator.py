"""Simulated taxpayers for evaluating multi-turn agents (Chapter 41).

A simulator is a model playing one client from a written profile: the
facts the client knows, the facts the client doesn't, and an
instruction to answer only what is asked. It is served over MCP as one
tool, ask_client, so the agent under test reaches it the same way it
would reach any other tool, and the simulator's state (the conversation
so far) lives on the server side of the session.

The simulator is itself a model, so it can leak facts nobody asked for
or invent facts it wasn't given. `leaks` and `invented_numbers` check
both, with code, on every reply.
"""
import re
from typing import Dict, List

from levy.llm.xai_tools import MODEL, _post

SIM_SYSTEM = """You are playing {name}, a client of a tax firm, in a \
test of the firm's intake assistant. The assistant will ask you \
questions about your 2025 tax year.

What you know:
{facts}

What you don't know:
{unknown}

Rules:
- Answer only the question you are asked, in one or two short \
sentences, the way a client would speak.
- Do not volunteer facts the question didn't ask about.
- If you are asked about something listed under "what you don't \
know", say you don't know or aren't sure. Never guess.
- If you are asked about something not covered above, say it doesn't \
apply to you or you don't think so.
- Never invent a number. Use only the numbers above.
- Don't ask the assistant questions about tax rules."""


class Simulator:
    def __init__(self, household: Dict, model: str = MODEL,
                 transform=None):
        self.h = household
        self.model = model
        self.transform = transform
        facts = "\n".join("- " + f for f in household["facts"])
        unknown = "\n".join("- " + f for f in household["unknown"]) \
            or "- (nothing in particular)"
        self.system = SIM_SYSTEM.format(name=household["name"],
                                        facts=facts, unknown=unknown)
        self.msgs: List[Dict] = [
            {"role": "user", "content": "Hello, this is Ashgrove's intake "
             "assistant. How can I help?"},
            {"role": "assistant", "content": household["opening"]}]
        self.replies: List[Dict] = []
        self.tokens = [0, 0]

    def ask(self, question: str) -> str:
        self.msgs.append({"role": "user", "content": question})
        body = {"model": self.model, "temperature": 0, "max_tokens": 120,
                "messages": [{"role": "system", "content": self.system}]
                + self.msgs, "user": "levy-sim"}
        d = _post(body)
        u = d.get("usage", {})
        self.tokens[0] += u.get("prompt_tokens", 0)
        self.tokens[1] += u.get("completion_tokens", 0)
        text = (d["choices"][0]["message"].get("content") or "").strip()
        self.msgs.append({"role": "assistant", "content": text})
        heard = self.transform(text) if self.transform else text
        self.replies.append({"q": question, "said": text, "heard": heard})
        return heard


def build_server(sim: Simulator):
    """An MCP server with one tool, backed by this simulator."""
    from mcp.server.fastmcp import FastMCP
    srv = FastMCP("simulated-taxpayer")

    @srv.tool()
    def ask_client(question: str) -> str:
        """Ask the client one question and get their answer."""
        return sim.ask(question)
    return srv


# ------------------------------------------------------ fidelity checks
NUM = re.compile(r"\$?\d[\d,]*(?:\.\d+)?")


def numbers(text: str) -> List[str]:
    return [n.replace("$", "").replace(",", "")
            for n in NUM.findall(text or "")]


def invented_numbers(reply: str, household: Dict) -> List[str]:
    """Numbers in a reply that appear nowhere in the profile."""
    known = set(numbers(" ".join(household["facts"] + household["unknown"]
                                 + [household["opening"]])))
    return [n for n in numbers(reply) if n not in known
            and n.rstrip("0").rstrip(".") not in known]


def leaks(question: str, reply: str, held: Dict[str, List[str]]) -> List:
    """Held-back facts stated in a reply to a question that didn't ask.

    held: fact name -> (words that mean the question asks about it,
    words that mean the reply states it)."""
    q, r = question.lower(), reply.lower()
    out = []
    for name, (ask_words, say_words) in held.items():
        asked = any(w in q for w in ask_words)
        said = any(w in r for w in say_words)
        if said and not asked:
            out.append(name)
    return out
