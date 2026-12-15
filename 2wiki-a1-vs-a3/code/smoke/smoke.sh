#!/usr/bin/env bash
# The smoke test: every step of REPRODUCE.md on a small subset (60 passages, 20 questions outside the main set of 578).
# It checks that the steps run and produce a score. Its score is not a result: do not compare or report it.
#
#   bash code/smoke/smoke.sh <work dir>
#
# Needs: git, uv, Python 3.11+ (for kgspin-core) and Python 3; Modal set up (`modal setup`) with a secret holding
# OPENROUTER_API_KEY, named in KGSPIN_RESULTS_SECRET; OPENROUTER_API_KEY in this shell for the LLM-row step.
# Cost when we ran its steps: about USD 0.13 of Modal and about USD 0.10 of LLM calls (SMOKE.md).
# Repository URLs and tags: those of REPRODUCE.md step 2. Each comment keeps the private commit our own runs used;
# the smoke test was run on those commits, not yet on the tags.
set -euo pipefail

mkdir -p "${1:?usage: smoke.sh <work dir>}"
W="$(cd "$1" && pwd)"
HERE="$(cd "$(dirname "$0")/.." && pwd)"            # this folder's code/
GH=https://github.com/kgspin
CORE_DET=v0.3.0                                      # REPRODUCE.md step 2 (deterministic graph); our run: private acf9c255
CORE_LLM=v0.3.0                                      # ../2wiki-llm-under-schema (LLM row); our run: private f11eec0b (engine code
                                                     # = 9f2eea94); v0.3.0 adds an agentic-path fix, and the LLM row is not
                                                     # shown to reproduce under it (METHODOLOGY.md)
ERRORS=v0.1.0                                        # our run: private 5b244e3a
INTERFACE=v0.59.0                                    # our run: private f016cb17
BLUEPRINT=v0.2.1                                     # the bundle, genre and flows read here are byte-identical to v0.1.0
HF=https://huggingface.co/datasets/osunlp/HippoRAG_2/resolve/5ec05b38deecc3318bb432c69865959c56058990
ENVV=(KGSPIN_INFERENCE_BACKEND=torch-cpu PYTHONHASHSEED=0 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4)
cd "$W"

echo "== 1. data, and the subset"
curl -sfL -o 2wikimultihopqa.json "$HF/2wikimultihopqa.json"
curl -sfL -o 2wikimultihopqa_corpus.json "$HF/2wikimultihopqa_corpus.json"
python3 "$HERE/smoke/select_subset.py" --questions 2wikimultihopqa.json --corpus 2wikimultihopqa_corpus.json --out subset
python3 - <<'EOF'
import json
d = json.load(open("subset/corpus.json"))
open("subset/corpus.jsonl", "w").write("".join(json.dumps({"title": x["title"], "text": x["text"]}, ensure_ascii=False) + "\n" for x in d))
EOF

echo "== 2. the engine"
fetch() { mkdir -p "$1" && git -C "$1" init -q && { git -C "$1" remote add origin "$GH/$2.git" 2>/dev/null || true; } \
          && git -C "$1" fetch -q --depth 1 origin "$3" && git -C "$1" checkout -q FETCH_HEAD; }
fetch kgspin-errors kgspin-errors "$ERRORS"
fetch kgspin-interface kgspin-interface "$INTERFACE"
fetch kgspin-core kgspin-core "$CORE_DET"
fetch kgspin-blueprint kgspin-blueprint "$BLUEPRINT"
BP="$W/kgspin-blueprint"
(cd kgspin-core && uv sync -q)

echo "== 2. our graph, both pipelines, with the no-subject fallback"
python3 "$HERE/make_docs.py" --corpus subset/corpus.json --core kgspin-core --python kgspin-core/.venv/bin/python --out work
for f in discovery_deep fan_out_deep; do
  python3 - "$f" <<'EOF'
import json, sys
f = sys.argv[1]; d = json.load(open("work/docs.json"))
for e in d: e["out"] = e["out"].replace("/work/out/", f"/work/out/{f}/")
json.dump(d, open(f"work/docs-{f}.json", "w"))
EOF
  run() { (cd kgspin-core && env "${ENVV[@]}" .venv/bin/python scripts/spec/run_v63_extract.py --docs "$W/work/$1" \
      --native "$BP/examples/twowiki-sr.v6.3.48.compiled.json" --genre "$BP/references/genres/news_article.GENRE-v6.3.yaml" \
      --flow "$f" --flow-dir "$BP/references/flows" --out "$W/work/out/$f" --docs-results "$W/work/results-$1" \
      --allow-model-download > "$W/work/run-$1.log" 2>&1) || true; }   # exits 4 when any passage was refused
  run "docs-$f.json"
  python3 - "$f" <<'EOF'
import json, sys, pathlib
f = sys.argv[1]; r = []
for e in json.load(open(f"work/docs-{f}.json")):
    if json.load(open(pathlib.Path(e["out"]) / f"{e['doc']}-output.json")).get("run_refused"):
        r.append({k: v for k, v in e.items() if k not in ("main_entity", "main_entity_alias")} | {"no_protagonist": True})
json.dump(r, open(f"work/docs-{f}-pass2.json", "w")); print(f, "refused, run again with no subject:", len(r))
EOF
  run "docs-$f-pass2.json"
done

echo "== 3. convert"
python3 "$HERE/convert_to_openie.py" --passages subset/corpus.jsonl --flow work/out/discovery_deep \
  --flow work/out/fan_out_deep --out work/ours/openie_results_ner_meta-llama_llama-3.3-70b-instruct.json

echo "== 4. retrieval only, on one hosted GPU (ours, then HippoRAG 2's own graph)"
(cd "$HERE/.." && modal run code/modal_retrieval.py::download)
for arm in ours hipporag; do
  extra="--corpus-len 60 --provider-order CoreWeave --provider-quantization fp16"
  oie=(); [ "$arm" = ours ] && oie=(--openie "$W/work/ours/openie_results_ner_meta-llama_llama-3.3-70b-instruct.json")
  (cd "$HERE/.." && KGSPIN_RESULTS_TIMEOUT=${KGSPIN_RESULTS_TIMEOUT:-420} modal run code/modal_retrieval.py \
     --questions "$W/subset/questions.json" --corpus "$W/subset/corpus.json" "${oie[@]}" --out "$W/runs/$arm" --extra "$extra")
done

echo "== 5. score (step passes when a score is produced; the numbers are not a result)"
python3 "$HERE/score_recall.py" --a runs/ours/query_solutions.jsonl --b runs/hipporag/query_solutions.jsonl \
  --pooled-a runs/ours/pooled.json --pooled-b runs/hipporag/pooled.json --questions subset/questions.json --k 5 > score.json
echo "score written: $W/score.json"

echo "== the LLM row's runner, 10 passages"
fetch kgspin-core-f11 kgspin-core "$CORE_LLM"
(cd kgspin-core-f11 && uv sync -q --extra openai)
python3 -c "import json; d=json.load(open('work/docs.json'))[:10]; json.dump([{k:v for k,v in e.items() if k!='out'} for e in d], open('work/docs-llm10.json','w'))"
python3 "$HERE/../../2wiki-llm-under-schema/code/run_llm_under_schema.py" --core kgspin-core-f11 \
  --python kgspin-core-f11/.venv/bin/python --docs work/docs-llm10.json --bundle "$BP/examples/twowiki-sr.v6.3.48.compiled.json" \
  --genre "$BP/references/genres/news_article.GENRE-v6.3.yaml" --flow-dir "$BP/references/flows" --out llm10 --workers 2 --batch 5
echo "smoke: every step ran"
