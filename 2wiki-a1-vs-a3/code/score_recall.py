"""Recall@k for two retrieval runs on the same questions, and the paired per-question bootstrap of their difference.

Standard library only. This is the scoring used for every Recall number in this folder.

Inputs
- ``--a`` and ``--b``: HippoRAG 2 retrieval output, one JSON object per line with ``_id`` (question id), ``docs``
  (retrieved passages, best first) and ``gold_docs`` (the question's supporting passages, as HippoRAG 2 loads them).
  Both files must carry the same questions with the same gold.
- ``--questions`` (optional): a 2WikiMultihopQA question file (a JSON list with ``_id`` and ``evidences``). With
  ``--non-temporal`` the questions are restricted to the non-temporal ones by the benchmark's temporal rule: a question is
  temporal if any of its ``evidences`` triples has relation ``date of birth``, ``date of death``,
  ``publication date`` or ``inception``. On HippoRAG 2's 1,000 2Wiki questions this leaves 578.

Definitions
- Recall@k for one question: ``|set(top k retrieved) & set(gold)| / |set(gold)|`` (0 when there is no gold); the
  run's Recall@k is the plain mean over questions. This is HippoRAG 2's own ``RetrievalRecall``; the script checks
  that it agrees with any ``pooled.json`` HippoRAG wrote beside the file (``--pooled-a``/``--pooled-b``).
- Paired bootstrap of the mean difference ``a - b``: per-question differences over the questions both carry;
  10,000 resamples with replacement, Python ``random.Random(20261128)``, each resample drawing n indices with
  ``randrange(n)`` in order; the 95% interval is the 2.5th and 97.5th percentiles of the sorted resampled means
  (nearest rank). Also the counts of questions where ``a`` is better, worse or tied. No p-value is computed.

    python score_recall.py --a A1/query_solutions.jsonl --b A3/query_solutions.jsonl \\
        --questions 2wikimultihopqa.json --non-temporal --k 5 --k 2
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

TEMPORAL = {"date of birth", "date of death", "publication date", "inception"}
KS = (1, 2, 5, 10, 20)


def read_solutions(p: Path) -> tuple[dict, dict]:
    sols, gold = {}, {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            sols[str(r["_id"])] = list(r["docs"])
            gold[str(r["_id"])] = sorted(set(r["gold_docs"]))
    return sols, gold


def per_question(retrieved, gold, k: int) -> float:
    g = set(gold)
    return len(set(retrieved[:k]) & g) / len(g) if g else 0.0


def paired_bootstrap(a: dict, b: dict, resamples: int = 10_000, seed: int = 20261128) -> dict:
    qs = sorted(set(a) & set(b))
    n = len(qs)
    d = [a[q] - b[q] for q in qs]
    rng = random.Random(seed)
    means = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples))
    lo = means[max(0, math.ceil(0.025 * resamples) - 1)]
    hi = means[min(resamples - 1, math.ceil(0.975 * resamples) - 1)]
    better = sum(1 for q in qs if a[q] > b[q])
    worse = sum(1 for q in qs if a[q] < b[q])
    return {"n": n, "mean_diff": round(sum(d) / n, 6), "ci95": [round(lo, 6), round(hi, 6)],
            "better": better, "worse": worse, "tied": n - better - worse, "resamples": resamples, "seed": seed}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", type=Path, required=True)
    ap.add_argument("--b", type=Path, required=True)
    ap.add_argument("--pooled-a", type=Path)
    ap.add_argument("--pooled-b", type=Path)
    ap.add_argument("--questions", type=Path)
    ap.add_argument("--non-temporal", action="store_true")
    ap.add_argument("--k", type=int, action="append", help="k for the bootstrap (default 5)")
    a = ap.parse_args(argv)
    sa, ga = read_solutions(a.a)
    sb, gb = read_solutions(a.b)
    if ga != gb:
        raise SystemExit("refused: the two runs do not carry the same questions with the same gold")
    for sols, pooled in ((sa, a.pooled_a), (sb, a.pooled_b)):
        if pooled:
            ref = json.loads(pooled.read_text()).get("retrieval", {})
            for k in KS:
                if f"Recall@{k}" in ref:
                    ours = round(sum(per_question(sols[q], ga[q], k) for q in ga) / len(ga), 4)
                    if ours != round(ref[f"Recall@{k}"], 4):
                        raise SystemExit(f"refused: Recall@{k} {ours} disagrees with HippoRAG's {ref[f'Recall@{k}']}")
    qs = sorted(ga)
    if a.non_temporal:
        if not a.questions:
            raise SystemExit("--non-temporal needs --questions")
        ev = {str(q["_id"]): q.get("evidences") or [] for q in json.loads(a.questions.read_text())}
        qs = [q for q in qs if not any(len(e) > 1 and e[1] in TEMPORAL for e in ev[q])]
    if not qs:
        raise SystemExit("refused: no question left to score (with --non-temporal, the files hold only temporal "
                         "questions; drop --non-temporal)")
    out = {"questions": len(qs), "recall": {}, "bootstrap_a_minus_b": {}}
    for name, sols in (("a", sa), ("b", sb)):
        out["recall"][name] = {f"Recall@{k}": round(100 * sum(per_question(sols[q], ga[q], k) for q in qs) / len(qs), 2)
                               for k in KS}
    for k in a.k or [5]:
        pa = {q: per_question(sa[q], ga[q], k) for q in qs}
        pb = {q: per_question(sb[q], ga[q], k) for q in qs}
        out["bootstrap_a_minus_b"][f"Recall@{k}"] = paired_bootstrap(pa, pb)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
