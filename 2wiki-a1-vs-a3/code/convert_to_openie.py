"""Convert our graph (two kgspin-core pipelines, merged per passage) into HippoRAG 2's OpenIE input file.

HippoRAG 2 builds its graph from one JSON file of per-passage OpenIE results. This script writes that file from our
extraction instead of from HippoRAG's LLM, so HippoRAG 2's own indexing and retrieval run unchanged on our triples.
Standard library only.

Inputs
- ``--passages``: a JSON Lines file, one passage per line, in corpus order: ``{"title": ..., "text": ...}``. Each
  passage is used exactly as HippoRAG 2's main.py builds it: ``f"{title}\\n{text}"``.
- ``--flow DIR`` (once per pipeline, in this order: discovery_deep, then fan_out_deep): kgspin-core's output for each
  passage, one file per passage named ``<chunk key>-output.json`` (directly in DIR, or in ``DIR/<chunk key>/`` as
  kgspin-core writes it), where the chunk key is HippoRAG's own:
  ``"chunk-" + md5(f"{title}\\n{text}")``. Each file holds core's ``admitted_entities`` (``surface``, ``object_id``)
  and ``relationships`` (``subject``, ``predicate``, ``object`` as object ids).

The rules, in order
1. Normalised name ``norm``: Unicode NFKD, combining marks removed, casefold, every run of characters outside
   ``[a-z0-9]`` replaced by one space, stripped.
2. Merge per passage, pipelines in the order given: one entity per ``norm(surface)`` (the first pipeline's surface is
   kept); a relationship is kept only when both its ends are admitted entities; duplicates under
   ``(norm(subject), predicate, norm(object))`` are kept once. Nothing else is judged or dropped.
3. Graph over the corpus: one node per ``norm(surface)`` across all passages. Its name is the FIRST surface seen in
   corpus order (so one spelling is used for that node everywhere).
4. HippoRAG's file: one record per passage, in corpus order: ``idx`` (the chunk key), ``passage``,
   ``extracted_entities`` (the node names that occur in the passage, nodes in sorted ``norm`` order, each once) and
   ``extracted_triples`` (``[subject name, predicate, object name]`` in extraction order; a triple is dropped when
   either end's normalised name is empty, e.g. a name written only in a non-Latin script), plus HippoRAG's
   ``avg_ent_chars`` / ``avg_ent_words``, rounded to 4 places as ``save_openie_results`` does. Written with
   ``json.dump`` defaults, as HippoRAG writes it.

    python convert_to_openie.py --passages passages.jsonl --flow out/discovery_deep --flow out/fan_out_deep \\
        --out save/openie_results_ner_meta-llama_llama-3.3-70b-instruct.json

The file name is the one HippoRAG 2 reads from its ``save_dir`` for ``llm_name`` meta-llama/llama-3.3-70b-instruct.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def norm(s: object) -> str:
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return _NON_ALNUM.sub(" ", s.casefold()).strip()


def chunk_key(passage: str) -> str:
    return "chunk-" + hashlib.md5(passage.encode("utf-8")).hexdigest()


def merge_passage(outputs: list[dict]) -> tuple[list[str], list[tuple[str, str, str]]]:
    """Rule 2 for one passage: (entity surfaces in merge order, triples as (subject surface, predicate, object
    surface) in merge order)."""
    ents: dict[str, str] = {}            # norm -> first surface
    order: list[str] = []
    rels: dict[tuple, tuple] = {}
    for out in outputs:
        by_id: dict[str, str] = {}
        for e in out.get("admitted_entities") or []:
            k = norm(e["surface"])
            by_id[str(e["object_id"])] = k
            if k not in ents:
                ents[k] = str(e["surface"])
                order.append(k)
        for r in out.get("relationships") or []:
            s, o = by_id.get(str(r["subject"])), by_id.get(str(r["object"]))
            if s is None or o is None:
                continue
            key = (s, str(r.get("predicate", "")), o)
            rels.setdefault(key, (ents[s], key[1], ents[o]))
    return [ents[k] for k in order], list(rels.values())


def convert(passages: list[str], per_passage: list[list[dict]]) -> dict:
    merged = [merge_passage(outs) for outs in per_passage]
    name: dict[str, str] = {}            # rule 3: norm -> first surface in corpus order
    where: dict[str, list[int]] = {}     # norm -> passages it occurs in, first-seen order
    for i, (surfaces, _) in enumerate(merged):
        for s in surfaces:
            k = norm(s)
            name.setdefault(k, s)
            if i not in where.setdefault(k, []):
                where[k].append(i)
    ents: list[list[str]] = [[] for _ in passages]
    seen: list[set] = [set() for _ in passages]
    for k in sorted(name):
        for i in where[k]:
            if name[k] not in seen[i]:
                seen[i].add(name[k])
                ents[i].append(name[k])
    docs = []
    for i, p in enumerate(passages):
        triples = [[name[norm(s)], pr, name[norm(o)]] for s, pr, o in merged[i][1] if norm(s) and norm(o)]
        for t in triples:
            if any(not isinstance(x, str) or x == "" for x in t):
                raise SystemExit(f"refused: passage {i} has a triple with an empty element: {t}")
        docs.append({"idx": chunk_key(p), "passage": p, "extracted_entities": ents[i], "extracted_triples": triples})
    n = sum(len(d["extracted_entities"]) for d in docs)
    chars = sum(len(e) for d in docs for e in d["extracted_entities"])
    words = sum(len(e.split()) for d in docs for e in d["extracted_entities"])
    return {"docs": docs, "avg_ent_chars": round(chars / n, 4) if n else 0,
            "avg_ent_words": round(words / n, 4) if n else 0}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--passages", type=Path, required=True)
    ap.add_argument("--flow", type=Path, action="append", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    rows = [json.loads(line) for line in a.passages.read_text(encoding="utf-8").splitlines() if line.strip()]
    passages = [f"{r['title']}\n{r['text']}" for r in rows]
    if len(set(passages)) != len(passages):
        raise SystemExit("refused: duplicate passages (chunk keys would collide)")
    per_passage = []
    for p in passages:
        outs = []
        for d in a.flow:
            k = chunk_key(p)
            f = d / f"{k}-output.json"
            if not f.is_file():          # kgspin-core's own layout: one folder per passage
                f = d / k / f"{k}-output.json"
            if not f.is_file():
                raise SystemExit(f"refused: missing {d / f'{k}-output.json'} (or {d / k / f'{k}-output.json'})")
            outs.append(json.loads(f.read_text(encoding="utf-8")))
        per_passage.append(outs)
    o = convert(passages, per_passage)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w") as fh:
        json.dump(o, fh)
    raw = a.out.read_bytes()
    print(json.dumps({"passages": len(o["docs"]), "triples": sum(len(d["extracted_triples"]) for d in o["docs"]),
                      "sha256": hashlib.sha256(raw).hexdigest()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
