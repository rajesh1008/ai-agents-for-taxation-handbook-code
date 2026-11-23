"""The arithmetic verifier (Chapter 35).

Two checks on a model's text:
- expressions: every 'a op b ... = r' in the text is recomputed in
  Decimal; a stated result that does not follow is flagged;
- claims: the headline amount and any 'TAX: $X' final line are
  compared with the engine's number.
"""
import re
from decimal import Decimal

from levy.core.money import D

import ast

NUM = r"\$?\s?-?\d[\d,]*(?:\.\d+)?%?"
CHUNK = re.compile(
    r"((?:\(\s*)*" + NUM + r"(?:\s*\)?\s*[+\-−–×x*/]\s*(?:\(\s*)*"
    + NUM + r")+\s*\)*)\s*=\s*\*{0,2}\s*(" + NUM + r")")
_TOK = re.compile(NUM + r"|[+\-−–×x*/()]")
_OK = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add,
       ast.Sub, ast.Mult, ast.Div, ast.USub, ast.Call, ast.Name,
       ast.Load)


def _num(tok):
    t = tok.strip().replace("$", "").replace(",", "").replace(" ", "")
    if t.endswith("%"):
        return D(t[:-1]) / 100
    return D(t)


def _evaluate(lhs):
    """Evaluate + - × / and parentheses in Decimal, through a checked
    AST: numbers become Decimal('...') and nothing else is allowed."""
    out = []
    for tok in _TOK.findall(lhs):
        if tok in "+-−–×x*/()":
            out.append({"−": "-", "–": "-", "×": "*", "x": "*"}
                       .get(tok, tok))
        else:
            out.append(f"Dec('{_num(tok)}')")
    src = " ".join(out)
    tree = ast.parse(src, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, _OK):
            raise ValueError(src)
        if isinstance(node, ast.Name) and node.id != "Dec":
            raise ValueError(src)
    return eval(compile(tree, "<expr>", "eval"), {"__builtins__": {}},
                {"Dec": Decimal})


def _tol(result_tok):
    """Half a unit in the last place the result states: $2,562 may be
    2,561.50 to 2,562.50; $6,902.50 may be 6,902.495 to 6,902.505."""
    t = result_tok.replace(",", "")
    if "." in t:
        return Decimal(10) ** -len(t.split(".")[1].rstrip("%")) / 2
    return Decimal("0.5")


_CONT = re.compile(r"\s*[×x*/+\-−–]\s*\(?\s*\$?\d")


def expressions(text):
    """Return a list of (expression, stated, computed) that disagree.
    Each line is checked on its own, so a list bullet is never read as
    a minus sign; 'X% of' and 'X% on' are read as multiplication; a
    result that opens a further chain is checked in that chain."""
    bad = []
    for line in text.replace("\u2009", " ").splitlines():
        line = re.sub(r"^\s*[-*•]\s+", "", line)
        line = re.sub(r"(\d%)\s+(?:of|on)\s+(?:the\s+\w+\s+)?", r"\1 × ",
                      line)
        pos = 0
        while True:
            m = CHUNK.search(line, pos)
            if not m:
                break
            pos = m.start(2)
            lhs, rhs = m.group(1), m.group(2)
            if rhs.strip().endswith("%") or _CONT.match(line, m.end(2)):
                continue
            before = line[:m.start(1)].rstrip()
            if lhs.lstrip().startswith("(") and before and \
                    before[-1] not in "=:+-−–×x*/(":
                continue          # a parenthetical range after a number
            if lhs.count("(") != lhs.count(")"):
                lhs = lhs.lstrip("( ")
                if lhs.count("(") != lhs.count(")"):
                    continue
            try:
                got = _evaluate(lhs)
                stated = _num(rhs)
            except Exception:
                continue
            if abs(got - stated) > _tol(rhs):
                bad.append((m.group(0).strip(), stated, got))
    return bad


FINAL = re.compile(r"TAX:\s*\$?\s?([\d,]+(?:\.\d+)?)", re.I)


def final_amount(text):
    m = FINAL.findall(text)
    return D(m[-1].replace(",", "")) if m else None


def claims(text, expected, tolerance=Decimal("1")):
    """Compare the headline and the final line with the engine."""
    from levy.correctness.detect import headline_amount
    out = {}
    for k, v in (("headline", headline_amount(text)),
                 ("final", final_amount(text))):
        if v is not None:
            out[k] = abs(v - D(expected)) <= tolerance
    return out


def verify(text, expected=None):
    r = {"expressions": expressions(text)}
    if expected is not None:
        r["claims"] = claims(text, expected)
    r["ok"] = not r["expressions"] and all(r.get("claims", {}).values())
    return r
