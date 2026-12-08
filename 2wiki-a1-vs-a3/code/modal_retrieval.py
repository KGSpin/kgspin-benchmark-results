"""Run ``run_retrieval_only.py`` (REPRODUCE.md step 4) on one hosted GPU with Modal, for readers without a local GPU.

Optional. Any Linux machine with a large enough NVIDIA GPU can run ``run_retrieval_only.py`` directly instead (see
REPRODUCE.md, "Bring your own inference and compute").

    pip install modal && modal setup
    modal secret create my-openrouter OPENROUTER_API_KEY=<your key>      # or OPENAI_API_KEY for another provider
    modal run code/modal_retrieval.py::download                           # once: NV-Embed-v2 into a Modal volume
    KGSPIN_RESULTS_SECRET=my-openrouter KGSPIN_RESULTS_TIMEOUT=1800 \\
    modal run code/modal_retrieval.py --questions q.json --corpus corpus.json \\
        --openie ours/openie_results_ner_meta-llama_llama-3.3-70b-instruct.json --out runs/ours \\
        --extra "--corpus-len 60 --provider-order CoreWeave --provider-quantization fp16"

- **Image:** Python 3.10, the hash-locked environment in ``requirements-hipporag-gpu.lock.txt``, then the HippoRAG
  2.0.0a4 wheel by hash without its dependencies (``pip install hipporag==2.0.0a4`` alone fails: it declares a
  version of ``openai`` that was never published).
- **Model:** NV-Embed-v2 at the pinned revision, downloaded once into the volume ``kgspin-results-nvembed`` by a CPU
  function, so the GPU is not billed while it downloads.
- **GPU:** one NVIDIA L40S (48 GB). ``KGSPIN_RESULTS_TIMEOUT`` (seconds, default 1800) caps the GPU function's run
  time, which caps its cost. ``KGSPIN_RESULTS_SECRET`` names your Modal secret (default ``my-openrouter``). Both are
  environment variables because Modal fixes them when the app is defined.
- **Key:** it reaches the container only as the Modal secret you name. If the secret holds ``OPENROUTER_API_KEY`` and
  not ``OPENAI_API_KEY``, the container copies it to ``OPENAI_API_KEY``, the name HippoRAG 2 reads. It is never
  printed or written.
- **Output:** ``query_solutions.jsonl`` and ``pooled.json`` are written to ``--out`` on your machine.
"""

from __future__ import annotations

import os
import shlex
from pathlib import Path

import modal

APP = "kgspin-results-retrieval"
NV_EMBED = "nvidia/NV-Embed-v2"
NV_EMBED_REVISION = "c50d55f43bde7e6a18e0eaa15a62fd63a930f1a1"
MODELS = "/models"
HERE = Path(__file__).resolve().parent

app = modal.App(APP)
models = modal.Volume.from_name("kgspin-results-nvembed", create_if_missing=True)
image = (modal.Image.debian_slim(python_version="3.10")
         .pip_install_from_requirements(str(HERE / "requirements-hipporag-gpu.lock.txt"))
         .add_local_file(str(HERE / "requirements-hipporag-wheel.txt"), "/opt/wheel.txt", copy=True)
         .run_commands("pip install --no-deps -r /opt/wheel.txt")
         .env({"HF_HOME": f"{MODELS}/hf"})
         .add_local_file(str(HERE / "run_retrieval_only.py"), "/opt/run_retrieval_only.py"))


@app.function(image=image, volumes={MODELS: models}, timeout=3600, cpu=2.0, memory=8192)
def download() -> str:
    from huggingface_hub import snapshot_download
    p = snapshot_download(NV_EMBED, revision=NV_EMBED_REVISION)
    # HippoRAG loads the model by name, which resolves refs/main; point it at the pinned revision so an offline
    # load finds this snapshot and no other.
    refs = Path(os.environ["HF_HOME"]) / "hub" / ("models--" + NV_EMBED.replace("/", "--")) / "refs"
    refs.mkdir(parents=True, exist_ok=True)
    (refs / "main").write_text(NV_EMBED_REVISION)
    models.commit()
    return p


def _gpu(timeout: int):
    return app.function(image=image, volumes={MODELS: models}, gpu="L40S", timeout=timeout, cpu=4.0, memory=32768,
                        secrets=[modal.Secret.from_name(os.environ.get("KGSPIN_RESULTS_SECRET", "my-openrouter"))])


@_gpu(int(os.environ.get("KGSPIN_RESULTS_TIMEOUT", "1800")))
def retrieve(files: dict[str, bytes], extra: list[str]) -> dict[str, str]:
    import subprocess
    import sys
    import tempfile
    if not os.environ.get("OPENAI_API_KEY") and os.environ.get("OPENROUTER_API_KEY"):
        os.environ["OPENAI_API_KEY"] = os.environ["OPENROUTER_API_KEY"]
    os.environ["HF_HUB_OFFLINE"] = "1"
    w = Path(tempfile.mkdtemp())
    for name, data in files.items():
        (w / name).write_bytes(data)
    cmd = [sys.executable, "/opt/run_retrieval_only.py", "--questions", str(w / "questions.json"),
           "--corpus", str(w / "corpus.json"), "--save-dir", str(w / "save"), "--out", str(w / "out"), *extra]
    if "openie.json" in files:
        cmd += ["--openie", str(w / "openie.json")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    tail = (r.stdout[-3000:] + "\n" + r.stderr[-6000:]).strip()
    if r.returncode != 0:
        return {"rc": str(r.returncode), "log": tail}
    return {"rc": "0", "log": tail, "query_solutions.jsonl": (w / "out" / "query_solutions.jsonl").read_text(),
            "pooled.json": (w / "out" / "pooled.json").read_text()}


@app.local_entrypoint()
def main(questions: str, corpus: str, out: str, openie: str = "", extra: str = "") -> None:
    files = {"questions.json": Path(questions).read_bytes(), "corpus.json": Path(corpus).read_bytes()}
    if openie:
        files["openie.json"] = Path(openie).read_bytes()
    res = retrieve.remote(files, shlex.split(extra))
    o = Path(out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "modal-log.txt").write_text(res["log"])
    if res["rc"] != "0":
        raise SystemExit(f"run_retrieval_only.py failed (rc {res['rc']}); see {o / 'modal-log.txt'}")
    for k in ("query_solutions.jsonl", "pooled.json"):
        (o / k).write_text(res[k])
    print(f"wrote {o / 'query_solutions.jsonl'} and {o / 'pooled.json'}")
