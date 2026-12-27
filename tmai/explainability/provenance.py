"""Follow a claim to its source, and check that the source still says so."""
from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path

from tmai.retrieval.corpus import sha
from tmai.types import Claim, Evidence, EvidenceKind


def trace(claims: Sequence[Claim], evidence: Sequence[Evidence], model_run_id: str) -> list[dict]:
    """Edges claim -> source. Raises if any claim cannot be traced."""
    known, edges = {e.id: e for e in evidence}, []
    for i, c in enumerate(claims):
        if not c.cites:
            raise ValueError(f"claim {i} has no source")
        for s in c.cites:
            if s == model_run_id:
                edges.append({"claim": i, "source": s, "kind": "model_run"})
            elif s in known:
                e = known[s]
                edges.append({"claim": i, "source": s, "kind": e.kind.value, "origin": e.source.origin, "locator": e.source.locator})
            else:
                raise ValueError(f"claim {i} cites an unknown source {s}")
    return edges


def resolve(e: Evidence, corpus: Path) -> bool:
    """Re-read the stored abstract and compare the cited characters."""
    if e.kind is not EvidenceKind.LITERATURE:
        return sha(e.content) == e.source.sha256
    pmid = e.source.origin.removeprefix("PMID:")
    a, b = map(int, re.fullmatch(r"abstract:(\d+)-(\d+)", e.source.locator).groups())
    for line in Path(corpus).read_text().splitlines():
        r = json.loads(line)
        if r["pmid"] == pmid:
            return sha(r["abstract"]) == e.source.sha256 and r["abstract"][a:b] == e.content
    return False
