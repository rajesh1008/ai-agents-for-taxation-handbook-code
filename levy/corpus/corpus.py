"""The corpus: ingest, provenance for every chunk, and point-in-time lookup (Chapter 14).

A chunk is one provision in one version, with everything needed to show where
it came from: the canonical citation, the source, the URL, the date we
retrieved it, a hash of the exact text, the licence, the act that made this
version and the tax years it governs.
"""
import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Dict, List, Optional

from .cite import Cite, from_id, parse
from .provisions import cross_refs, split
from .sources import Use, source
from .versions import NoVersion, Version, VersionStore


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    cite_id: str
    text: str
    source_key: str
    url: str
    retrieved: str
    sha256: str
    licence: str
    enacted_by: str
    enacted: str
    first_year_begins: str
    last_year_begins: Optional[str]
    refs: tuple


class NotIngestible(PermissionError):
    pass


@dataclass
class Corpus:
    chunks: Dict[str, Chunk] = field(default_factory=dict)
    store: VersionStore = field(default_factory=VersionStore)
    log: List[str] = field(default_factory=list)

    def ingest(self, source_key: str, section: str, text: str, *, enacted: date,
               first_year_begins: date, last_year_begins: Optional[date],
               enacted_by: str, url: str, retrieved: date) -> List[Chunk]:
        src = source(source_key)                  # raises if unregistered
        if src.use in (Use.EXCLUDED, Use.METADATA_ONLY):
            raise NotIngestible(f"{source_key}: licence allows {src.use.name}, not text storage")
        sec = parse(section) if "/" not in section else from_id(section)
        made = []
        for p in split(sec, text):
            v = Version(p.cite.id, p.text, enacted, first_year_begins, last_year_begins,
                        enacted_by, source_key, url, retrieved)
            self.store.add(v)
            h = v.sha256
            cid = f"{p.cite.id}@{enacted.isoformat()}#{h[:8]}"
            ch = Chunk(cid, p.cite.id, p.text, source_key, url, retrieved.isoformat(), h,
                       src.licence, enacted_by, enacted.isoformat(),
                       first_year_begins.isoformat(),
                       last_year_begins.isoformat() if last_year_begins else None,
                       tuple(cross_refs(p.cite, p.text)))
            self.chunks[cid] = ch
            made.append(ch)
        self.log.append(f"ingested {len(made)} provisions of {sec.id} from {source_key} "
                        f"({enacted_by})")
        return made

    def lookup(self, cite_text: str, year_begins: date, known_as_of: date) -> Chunk:
        c = parse(cite_text) if "/" not in cite_text else from_id(cite_text)
        ans = self.store.governing(c.id, year_begins, known_as_of)
        v = ans.version
        cid = f"{v.cite_id}@{v.enacted.isoformat()}#{v.sha256[:8]}"
        return self.chunks[cid]

    def check_citation(self, cite_text: str, year_begins: date, known_as_of: date) -> str:
        """'ok', 'missing' (not in corpus at all) or 'not in force' for that year."""
        c = parse(cite_text)
        if not any(ch.cite_id == c.id or c.contains(from_id(ch.cite_id))
                   for ch in self.chunks.values()):
            return "missing"
        try:
            self.store.governing(c.id, year_begins, known_as_of)
            return "ok"
        except NoVersion:
            return "not in force"

    def dangling(self) -> Dict[str, List[str]]:
        """Cross-references that point outside the corpus: the coverage gaps."""
        have = {ch.cite_id for ch in self.chunks.values()}
        out: Dict[str, List[str]] = {}
        for ch in self.chunks.values():
            for r in ch.refs:
                rc = from_id(r)
                if r not in have and not any(rc.contains(from_id(h)) for h in have):
                    out.setdefault(r, []).append(ch.cite_id)
        return out

    def manifest(self) -> str:
        rows = [asdict(ch) for ch in sorted(self.chunks.values(), key=lambda c: c.chunk_id)]
        for r in rows:
            r["text"] = r["text"][:60]
        body = json.dumps(rows, indent=1, default=str)
        return body + "\n# manifest sha256 " + hashlib.sha256(body.encode()).hexdigest()
