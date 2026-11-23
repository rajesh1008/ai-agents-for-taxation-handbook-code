"""Experiment 5 (Chapter 48): can we say where each model came from?

Three checks, one per kind of model the book has used:
  1 the hosted model: count the `model` and `system_fingerprint`
    values across every cached xAI tool-loop response
  2 the NER model in the Hugging Face cache: hash model.safetensors
    and compare with the sha256 the Hub lists for that file
  3 the local Qwen 2.5 3B model in Ollama: hash the model layer and
    compare with the Ollama library manifest and with three GGUF
    repositories on the Hub
The public listings are fetched once and saved in sources/ so a
rerun compares against the same record.
Run: python3 -m chapters.ch48_mcp_supply_chain.provenance_exp
"""
import collections
import hashlib
import json
import urllib.request
from pathlib import Path

from levy.llm.client import CACHE_DIR

HERE = Path(__file__).parent
SRC = HERE / "sources"
HF = Path.home() / ".cache/huggingface/hub/models--dslim--bert-base-NER"
OLL = Path.home() / ".ollama/models"
LISTINGS = {
 "hf_bert_ner.json":
  ("https://huggingface.co/api/models/dslim/bert-base-NER/tree/main",
   {}),
 "hf_qwen_official.json":
  ("https://huggingface.co/api/models/Qwen/Qwen2.5-3B-Instruct-GGUF/"
   "tree/main", {}),
 "hf_qwen_bartowski.json":
  ("https://huggingface.co/api/models/bartowski/Qwen2.5-3B-Instruct-"
   "GGUF/tree/main", {}),
 "hf_qwen_lmstudio.json":
  ("https://huggingface.co/api/models/lmstudio-community/Qwen2.5-3B-"
   "Instruct-GGUF/tree/main", {}),
 "ollama_library_qwen2.5_3b.json":
  ("https://registry.ollama.ai/v2/library/qwen2.5/manifests/3b",
   {"Accept": "application/vnd.docker.distribution.manifest.v2+json"}),
}


def listing(name):
    p = SRC / name
    if not p.exists():
        url, hdr = LISTINGS[name]
        req = urllib.request.Request(url, headers=hdr)
        p.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    return json.loads(p.read_text())


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def fingerprints():
    c = collections.Counter()
    for p in CACHE_DIR.glob("tools_*.json"):
        r = json.loads(p.read_text())
        r = r.get("response", r)
        c[(r.get("model"), r.get("system_fingerprint"))] += 1
    return [{"model": m, "fingerprint": f, "responses": n}
            for (m, f), n in sorted(c.items(), key=lambda x: -x[1])]


def hf_check():
    snap = next((HF / "snapshots").iterdir())
    f = snap / "model.safetensors"
    got = sha256(f)
    hub = next(x for x in listing("hf_bert_ner.json")
               if x["path"] == "model.safetensors")["lfs"]["oid"]
    return {"snapshot": snap.name, "sha256": got,
            "blob_name": f.resolve().name, "hub_sha256": hub,
            "matches_hub": got == hub}


def ollama_check():
    m = json.loads((OLL / "manifests-v2/ollama.com/library/qwen2.5/"
                    "3b-instruct").read_text())
    layer = next(x for x in m["layers"]
                 if x["mediaType"].endswith(".model"))
    blob = OLL / "blobs" / layer["digest"].replace(":", "-")
    got = sha256(blob)
    lib = next(x for x in listing("ollama_library_qwen2.5_3b.json")
               ["layers"] if x["mediaType"].endswith(".model"))
    hub = {}
    for name in ("hf_qwen_official.json", "hf_qwen_bartowski.json",
                 "hf_qwen_lmstudio.json"):
        for x in listing(name):
            if "q4_k_m" in x["path"].lower():
                hub[name[3:-5]] = {"file": x["path"], "size": x["size"],
                                   "sha256": x["lfs"]["oid"],
                                   "matches": x["lfs"]["oid"] == got}
    return {"manifest_from": layer.get("from"), "size": layer["size"],
            "sha256": got, "matches_manifest_digest":
            "sha256:" + got == layer["digest"],
            "ollama_library": {"sha256": lib["digest"][7:],
                               "size": lib["size"],
                               "matches": lib["digest"][7:] == got},
            "hub": hub}


def main():
    out = {"fingerprints": fingerprints(), "hf": hf_check(),
           "ollama": ollama_check()}
    print(json.dumps(out, indent=1))
    (HERE / "provenance_results.json").write_text(json.dumps(out,
                                                            indent=1))


if __name__ == "__main__":
    main()
