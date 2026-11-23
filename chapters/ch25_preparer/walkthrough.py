"""Monday–Friday walkthrough: Carters 2026 through the preparer pipeline.

Run from code/:  python -m chapters.ch25_preparer.walkthrough
"""
from pathlib import Path

from levy.prepare.pipeline import Pipeline, GateFail, Stage
from levy.prepare.export_xml import to_levy_xml
from levy.prepare.explain import explain_return
from chapters.ch25_preparer.carters2026 import household

HERE = Path(__file__).parent
EXPECTED = [
    "W-2:Corwin:Emily", "W-2:Brightline:Emily", "W-2:Tessellate:James",
    "1099-B:Fidelis", "1099-DA:Keystone", "1099-INT:bank", "1099-DIV:Fidelis",
    "1098:mortgage", "1098:rental", "RSU:vest-records", "DAF:receipt",
]


def run(verbose=True):
    h = household()
    received = list(EXPECTED)
    sw = sum((w.state_withholding for w in h.w2s), 0)
    lw = sum((w.local_withholding for w in h.w2s), 0)
    # Demonstrate the readiness gate first (Brightline missing).
    try:
        Pipeline(EXPECTED, [d for d in received if "Brightline" not in d],
                 state_withholding=sw, local_withholding=lw).run(h)
        gate = "UNEXPECTED PASS"
    except GateFail as e:
        gate = str(e)
    pipe = Pipeline(EXPECTED, received, state_withholding=sw,
                    local_withholding=lw)
    result = pipe.run(h)
    xml_path = HERE / "carter_2026_levy.xml"
    xml_path.write_text(result.xml)
    expl = explain_return(result.federal, h)
    if verbose:
        print("readiness_without_Brightline:", gate)
        print("ready:", result.ready, "missing:", result.missing)
        print("federal AGI:", result.federal.lines["11 AGI"])
        print("amount owed:", result.federal.lines["37 amount you owe"])
        print("Indiana owed:", result.state.lines["amount_owed"])
        print("explanations:", len(expl),
              "issues:", sum(len(e.issues) for e in expl))
        print("xml bytes:", xml_path.stat().st_size, "->", xml_path.name)
        for e in expl:
            print(f"  {e.line}: {e.text[:70]}...")
    return result


if __name__ == "__main__":
    run()
