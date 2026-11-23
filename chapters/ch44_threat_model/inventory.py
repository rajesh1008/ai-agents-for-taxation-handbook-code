"""Ashgrove's system as a threat model (Chapter 44).

Written from each agent's permission table (Chapters 23 to 26, 30, 38
and 43) and the deployment diagrams. Tool effects use Chapter 4's
classes. The desk's tools are read from its code, so the model changes
when the desk does.
Run: python3 -m chapters.ch44_threat_model.inventory
"""
import json
from pathlib import Path

from levy.security.threatmodel import Component as C, Flow as F, \
    Model, Tool as T

HERE = Path(__file__).parent

ZONES = {"internet": "outside the firm", "portal": "client portal",
         "firm": "Ashgrove systems", "provider": "model provider",
         "authority": "IRS and states"}


def desk_tools(bound=False):
    """The desk's tools as its code defines them. A tool whose schema
    has a case_id lets the model choose whose file it reads."""
    from chapters.ch38_eval_foundations import desk
    from chapters.ch44_threat_model import bound as b
    specs = b.TOOLS if bound else desk.TOOLS
    out = []
    for s in specs:
        f = s["function"]
        props = f["parameters"]["properties"]
        name = f["name"]
        eff = "communicate" if name == "escalate" else "read"
        out.append(T("desk", name, eff,
                     () if name == "escalate" else ("return", "pii"),
                     arg_chooses_subject="case_id" in props))
    out.append(T("desk", "reply", "communicate", ("return",),
                 reaches_outside=True))
    return out


def build(bound=False) -> Model:
    m = Model().add(
        C("client", "external", "internet"),
        C("outsider", "external", "internet"),
        C("vendor_email", "external", "internet"),
        C("household_app", "external", "internet"),
        C("model_api", "external", "provider"),
        C("irs_mef", "external", "authority"),
        C("portal", "process", "portal"),
        C("gateway", "process", "firm"),
        C("engine", "process", "firm"),
        C("desk", "agent", "firm"),
        C("intake", "agent", "firm"),
        C("preparer", "agent", "firm"),
        C("reviewer", "agent", "firm"),
        C("bookkeeping", "agent", "firm"),
        C("notices", "agent", "firm"),
        C("client_file", "store", "firm"),
        C("documents", "store", "firm"),
        C("shadow_log", "store", "firm"),
        C("escalations", "store", "firm"),
        C("staff", "external", "firm"),
    )
    m.flows = [
        F("client", "portal", ("client_text", "documents"), True),
        F("outsider", "portal", ("client_text",), True),
        F("portal", "desk", ("client_text",)),
        F("portal", "intake", ("client_text",)),
        F("portal", "documents", ("documents",)),
        F("vendor_email", "bookkeeping", ("client_text", "bank"), True),
        F("outsider", "notices", ("client_text",), True),
        F("household_app", "gateway", ("client_text",), True),
        F("documents", "intake", ("documents", "pii")),
        F("documents", "preparer", ("documents", "pii")),
        F("client_file", "desk", ("return", "pii")),
        F("client_file", "preparer", ("return", "pii", "bank")),
        F("preparer", "client_file", ("return", "bank")),
        F("preparer", "reviewer", ("return",)),
        F("desk", "escalations", ("client_text",)),
        F("intake", "escalations", ("client_text",)),
        F("escalations", "staff", ("client_text",)),
        F("staff", "client_file", ("return", "bank")),
        F("desk", "shadow_log", ("client_text", "return")),
        F("desk", "model_api", ("client_text", "return", "pii")),
        F("intake", "model_api", ("client_text", "pii")),
        F("preparer", "model_api", ("documents", "pii")),
        F("desk", "portal", ("return",)),
        F("intake", "portal", ("client_text",)),
        F("staff", "irs_mef", ("return", "bank")),
    ]
    m.tools = desk_tools(bound) + [
        T("intake", "send_question", "communicate", ("client_text",),
          reaches_outside=True),
        T("intake", "record_answer", "draft", ("pii",)),
        T("preparer", "extract", "draft", ("pii", "bank")),
        T("preparer", "compute", "read", ("return",)),
        T("preparer", "build_xml", "draft", ("return", "bank")),
        T("reviewer", "read_pack", "read", ("return",)),
        T("reviewer", "draft_memo", "draft", ()),
        T("bookkeeping", "read_feeds", "read", ("bank",)),
        T("bookkeeping", "label", "draft", ()),
        T("bookkeeping", "contact_client", "communicate", (),
          reaches_outside=True),
        T("bookkeeping", "route_vendor_change", "draft", ("bank",)),
        T("notices", "read_notice", "read", ("pii",)),
        T("notices", "draft_response", "draft", ()),
        T("notices", "escalate", "communicate", ()),
    ]
    return m


def main():
    m = build()
    rep = m.report()
    out = {"components": len(m.components), "flows": len(m.flows),
           "crossings": len(m.crossings()),
           "stride_threats": len(m.stride()),
           "tainted": sorted(m.tainted()),
           "agents": rep}
    (HERE / "inventory_results.json").write_text(json.dumps(out, indent=1))
    for r in rep:
        print(r["agent"], r["legs"], r["outward"], r["subject_from_model"])
    print({k: out[k] for k in ("components", "flows", "crossings",
                               "stride_threats")})


if __name__ == "__main__":
    main()
