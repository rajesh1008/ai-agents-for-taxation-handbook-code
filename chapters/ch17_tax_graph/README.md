# Chapter 17: a tax ontology and knowledge graph

Library code lives in `levy/graph/`:

| Module | What it does |
|---|---|
| `ontology.py` | Node types, allowed relations, authority relations |
| `graph.py` | `TaxGraph`: typed property graph, a source on every edge, walks |
| `build.py` | Statute, forms and client layers; curated term map |
| `forms_us2025.py` | 2025 form flows and line-to-authority map, with sources |
| `query.py` | Literal linker, `authority_for`, `downstream`, `upstream` |
| `checks.py` | Cycles, terminal lines, authority without text, lines without authority |
| `proposals.py` | Software proposes edges with evidence; a named reviewer accepts |
| `xbrl.py` | companyfacts and iXBRL reader (scale, sign, dimensions, total members) |

Experiments (run from `code/`):

```bash
python -m chapters.ch17_tax_graph.multihop     # 12 multi-hop questions, 5 conditions
python -m chapters.ch17_tax_graph.peers_xbrl   # peer ETRs and taxes-paid tie-outs
```

`multihop` needs the Title 26 USLM XML at `/workspace/data/usc/usc26.xml` and the
Chapter 16 dense index cache. `peers_xbrl` reads SEC companyfacts JSON and two
10-K iXBRL files from `/workspace/data/sec/` (download from EDGAR; the SEC asks
for a descriptive User-Agent). Tests: `pytest tests/test_graph.py`.
