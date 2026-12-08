"""Pick the smoke test's small subset: 20 questions that are NOT in the main set of 578, and about 50 passages.

The smoke test checks the mechanics of REPRODUCE.md end to end on a small subset. Its score is not a result.

- **Questions:** 20 of the 422 temporal questions (a question is temporal if any of its evidence triples has relation
  date of birth, date of death, publication date or inception), drawn with ``random.Random(seed).sample`` from their
  ``_id``s in sorted order. The 578 non-temporal questions, the main set, are never picked.
- **Passages:** every corpus passage whose title is a supporting-fact title of a picked question, then other corpus
  passages drawn with the same generator until there are ``--passages`` in all, kept in corpus order.

    python select_subset.py --questions 2wikimultihopqa.json --corpus 2wikimultihopqa_corpus.json --out subset/

Writes ``subset/questions.json`` and ``subset/corpus.json`` (the same formats as the inputs) and ``subset/ids.json``
(the picked question ids and corpus positions). Prints counts only.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

TEMPORAL = {"date of birth", "date of death", "publication date", "inception"}
SEED = 20261205


def is_temporal(q: dict) -> bool:
    return any(e[1] in TEMPORAL for e in q.get("evidences") or [])


def select(questions: list[dict], corpus: list[dict], n_questions: int = 20, n_passages: int = 50,
           seed: int = SEED) -> tuple[list[dict], list[int]]:
    rng = random.Random(seed)
    temporal = sorted(q["_id"] for q in questions if is_temporal(q))
    picked = set(rng.sample(temporal, n_questions))
    qs = [q for q in questions if q["_id"] in picked]
    gold_titles = {t for q in qs for t, _ in q["supporting_facts"]}
    keep = {i for i, d in enumerate(corpus) if d["title"] in gold_titles}
    rest = sorted(set(range(len(corpus))) - keep)
    keep |= set(rng.sample(rest, max(0, n_passages - len(keep))))
    return qs, sorted(keep)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", type=Path, required=True)
    ap.add_argument("--corpus", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n-questions", type=int, default=20)
    ap.add_argument("--n-passages", type=int, default=50)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)
    questions = json.loads(a.questions.read_text(encoding="utf-8"))
    corpus = json.loads(a.corpus.read_text(encoding="utf-8"))
    qs, idx = select(questions, corpus, a.n_questions, a.n_passages, a.seed)
    write(a.out, qs, corpus, idx)
    return 0


def write(out: Path, qs: list[dict], corpus: list[dict], idx: list[int]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "questions.json").write_text(json.dumps(qs, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "corpus.json").write_text(json.dumps([corpus[i] for i in idx], ensure_ascii=False) + "\n",
                                     encoding="utf-8")
    (out / "ids.json").write_text(json.dumps({"questions": sorted(q["_id"] for q in qs), "corpus_positions": idx},
                                             indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"questions": len(qs), "temporal": sum(is_temporal(q) for q in qs), "passages": len(idx)}))


if __name__ == "__main__":
    sys.exit(main())
