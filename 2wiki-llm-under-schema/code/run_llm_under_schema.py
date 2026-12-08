"""Build the LLM-built graph held to our schema, per passage, with kgspin-core's public runner.

It runs kgspin-core's ``scripts/spec/run_v63_extract.py --docs`` (the public entry point) over the passages in
parallel batches, then the no-subject second pass, and writes ``final-index.json``: for each passage, the output to
score. ``code/convert_to_openie.py`` in ``../2wiki-a1-vs-a3`` then turns those outputs into HippoRAG 2's input.

    OPENROUTER_API_KEY=... python run_llm_under_schema.py --core <kgspin-core checkout> --python <its venv python> \\
        --docs docs.json --bundle twowiki-sr.v6.3.48.compiled.json --genre news_article.GENRE-v6.3.yaml \\
        --flow-dir <kgspin-blueprint>/references/flows --out run/ [--workers 4] [--batch 20]

``docs.json`` is the same list ``../2wiki-a1-vs-a3/REPRODUCE.md`` step 2 describes: one object per passage with
``doc``, ``path`` and either ``main_entity`` (plus ``main_entity_alias``) or ``no_protagonist: true``. The ``out``
field is set here, one folder per passage under ``--out``.

What it does:
1. **Pass 1.** The passages are split into batches of ``--batch``. Up to ``--workers`` batches run at once, each as
   one runner process. The runner prints ``[docs] i/n <doc>: rc=<code>`` for every passage it finishes; those lines
   are kept in ``<out>/logs/``.
2. **Pass 2.** Every passage pass 1 refused with rc 4 (the subject could not be placed) is run again with
   ``no_protagonist: true``, into ``<out>/out-fallback/``.
3. **``final-index.json``:** per passage, ``{"output": <path>, "pass": 1 or 2, "rc": <code>}``. The output is the
   second pass's where it ran, else the first's. A passage with no output file is listed with ``output: null``.
4. **``<out>/final/``:** one file per passage, ``<doc>-output.json``: a copy of the chosen output, or an empty one
   (no entities, no relations) for a passage with none. With ``doc`` set to HippoRAG's chunk key, as REPRODUCE.md
   step 2 says, this folder is ``convert_to_openie.py``'s ``--flow`` input (one ``--flow``, since this is one flow).

**Resumable:** a passage that already has an ``rc`` line in a log of the same pass is not run again. Stop the
script at any time and run the same command to continue.

**The key** is read by kgspin-core from the environment (``OPENROUTER_API_KEY``). This script never reads, prints or
stores it. Spend is not tracked here: set a limit on the key itself.

**Replies the engine cannot read:** kgspin-core's parser reads them as nothing, so that passage keeps an output with
no relations from that call. They are not retried here.

rc codes are kgspin-core's: 0 ok, 2 refused, 3 degraded, 4 subject not placed, 5 raised.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DOC_RC = re.compile(r"^\[docs\] \d+/\d+ (\S+): rc=(\d+)$", re.M)
MODEL = "meta-llama/llama-3.3-70b-instruct"
UPSTREAM = "deepinfra/turbo"
FLOW = "agentic_flash"


def done(logs: Path, pass_name: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for f in sorted(logs.glob(f"{pass_name}-*.log")):
        for doc, rc in DOC_RC.findall(f.read_text(encoding="utf-8", errors="replace")):
            out[doc] = int(rc)
    return out


def run_pass(a, pass_name: str, entries: list[dict], outdir: Path) -> dict[str, int]:
    logs = a.out / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    finished = done(logs, pass_name)
    todo = [e for e in entries if e["doc"] not in finished]
    start = len(list(logs.glob(f"{pass_name}-*.log")))
    batches = [todo[i:i + a.batch] for i in range(0, len(todo), a.batch)]
    print(f"{pass_name}: {len(entries)} passages, {len(finished)} already done, {len(batches)} batches to run",
          flush=True)

    def one(k_batch):
        k, batch = k_batch
        name = f"{pass_name}-{start + k:04d}"
        for e in batch:
            e["out"] = str(outdir / e["doc"])
        docs = a.out / "batches" / f"{name}.json"
        docs.parent.mkdir(parents=True, exist_ok=True)
        docs.write_text(json.dumps(batch, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        cmd = [str(a.python), str(a.core / "scripts/spec/run_v63_extract.py"), "--docs", str(docs),
               "--native", str(a.bundle), "--genre", str(a.genre), "--flow", a.flow, "--flow-dir", str(a.flow_dir),
               "--out", str(outdir), "--docs-results", str(a.out / "batches" / f"{name}-results.json"),
               "--provider", "openrouter", "--model", a.model, "--upstream", a.upstream]
        if a.allow_model_download:
            cmd.append("--allow-model-download")
        env = dict(os.environ, PYTHONHASHSEED="0", KGSPIN_INFERENCE_BACKEND="torch-cpu",
                   PYTHONPATH=str(a.core / "src"))
        with open(logs / f"{name}.log", "w", encoding="utf-8") as fh:
            rc = subprocess.call(cmd, cwd=a.core, env=env, stdout=fh, stderr=subprocess.STDOUT)
        text = (logs / f"{name}.log").read_text(encoding="utf-8", errors="replace")
        if "[DEGRADED] swallow flow.agentic_bindings.resolve_backend" in text:
            raise SystemExit(f"{name}: kgspin-core ran without its LLM backend (see {logs / f'{name}.log'}); "
                             "nothing from this batch is usable")
        got = done(logs, pass_name)
        missing = [e["doc"] for e in batch if e["doc"] not in got]
        print(f"{name}: process rc {rc}, {len(batch) - len(missing)} of {len(batch)} passages finished", flush=True)
        return missing

    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        missing = [d for m in pool.map(one, enumerate(batches)) for d in m]
    if missing:
        print(f"{pass_name}: {len(missing)} passages have no result yet (rerun the same command): {missing[:5]}",
              flush=True)
    return done(logs, pass_name)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", type=Path, required=True, help="a kgspin-core checkout")
    ap.add_argument("--python", type=Path, required=True, help="the Python of kgspin-core's environment")
    ap.add_argument("--docs", type=Path, required=True)
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--genre", type=Path, required=True)
    ap.add_argument("--flow-dir", type=Path, required=True)
    ap.add_argument("--flow", default=FLOW)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--upstream", default=UPSTREAM, help="OpenRouter provider pin, as kgspin-core takes it")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", type=int, default=20)
    ap.add_argument("--allow-model-download", action="store_true")
    a = ap.parse_args(argv)
    for p in ("core", "docs", "bundle", "genre", "flow_dir"):
        setattr(a, p, getattr(a, p).expanduser().resolve())
    a.python = a.python.expanduser().absolute()   # not resolve(): a venv's python is a symlink to the base one
    a.out = a.out.expanduser().resolve()
    if not os.environ.get("OPENROUTER_API_KEY"):
        print("set OPENROUTER_API_KEY in the environment", file=sys.stderr)
        return 2
    # kgspin-core needs its "openai" extra for the LLM backend (uv sync --extra openai). Without it the flow runs
    # with no LLM, returns rc 0 and empty outputs, and only logs a [DEGRADED] line: refuse up front instead.
    if subprocess.run([str(a.python), "-c", "import openai"], capture_output=True).returncode != 0:
        print("kgspin-core's environment lacks the openai SDK: run `uv sync --extra openai` in the kgspin-core "
              "checkout", file=sys.stderr)
        return 2
    docs = json.loads(a.docs.read_text(encoding="utf-8"))
    ids = [e["doc"] for e in docs]
    if len(ids) != len(set(ids)):
        print("docs.json lists a passage twice", file=sys.stderr)
        return 2

    rc1 = run_pass(a, "pass1", [dict(e) for e in docs], a.out / "out")
    refused = []
    for e in docs:
        if rc1.get(e["doc"]) == 4:
            e2 = {k: v for k, v in e.items() if k not in ("main_entity", "main_entity_alias")}
            e2["no_protagonist"] = True
            refused.append(e2)
    rc2 = run_pass(a, "pass2", refused, a.out / "out-fallback") if refused else {}

    index = {}
    for d in ids:
        p2 = a.out / "out-fallback" / d / f"{d}-output.json"
        p1 = a.out / "out" / d / f"{d}-output.json"
        if d in rc2:
            index[d] = {"output": str(p2) if p2.is_file() else None, "pass": 2, "rc": rc2[d]}
        else:
            index[d] = {"output": str(p1) if p1.is_file() else None, "pass": 1, "rc": rc1.get(d)}
    (a.out / "final-index.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")
    final = a.out / "final"
    final.mkdir(parents=True, exist_ok=True)
    for d, v in index.items():
        dst = final / f"{d}-output.json"
        if v["output"]:
            shutil.copyfile(v["output"], dst)
        else:
            dst.write_text(json.dumps({"doc": d, "admitted_entities": [], "relationships": []}) + "\n",
                           encoding="utf-8")
    counts = {"passages": len(ids), "pass1_finished": len(rc1), "pass2_run": len(refused), "pass2_finished": len(rc2),
              "without_output": sum(1 for v in index.values() if v["output"] is None),
              "rc": {str(k): sum(1 for v in index.values() if v["rc"] == k) for k in (0, 2, 3, 4, 5, None)}}
    print(json.dumps(counts), flush=True)
    return 0 if len(rc1) == len(ids) and len(rc2) == len(refused) else 1


if __name__ == "__main__":
    sys.exit(main())
