"""Index and retrieve with HippoRAG 2 at the pinned version, retrieval only (no QA reading, no EM/F1).

It makes the calls our runs made: HippoRAG 2.0.0a4's own ``index`` over the corpus, then its own ``retrieve`` (the
same call ``rag_qa`` makes before reading), with the configuration below. With ``--openie`` the graph arm uses that
OpenIE file (ours, from ``convert_to_openie.py``) instead of calling an LLM for OpenIE.

Not run from this repository: our scored runs used a private harness that makes these same calls. This script does
not pin the LLM provider as that harness did (see below); it uses OpenRouter's default routing.

Pinned settings (all public):
- HippoRAG 2.0.0a4 (PyPI wheel sha256 eee80804299cd37b485c7d09caa0b03a1e00609aaf884759e4ba3cdbd4a99a7a, upstream
  commit 242abfbefa03d6fce7a5c107e10ec24f22945b1f), Python 3.10.
- Data: Hugging Face dataset ``osunlp/HippoRAG_2`` at revision 5ec05b38deecc3318bb432c69865959c56058990:
  ``2wikimultihopqa.json`` (1,000 questions) and ``2wikimultihopqa_corpus.json`` (6,119 passages). Each passage is
  ``f"{title}\\n{text}"`` as HippoRAG's main.py builds it.
- Embedding model: ``nvidia/NV-Embed-v2`` at revision c50d55f43bde7e6a18e0eaa15a62fd63a930f1a1, on one NVIDIA L40S.
- LLM (the query-time fact filter, and OpenIE for HippoRAG's own arm): ``meta-llama/llama-3.3-70b-instruct`` through
  OpenRouter (``https://openrouter.ai/api/v1``). Our runs pinned the provider with OpenRouter's provider routing:
  DeepInfra (fp8) for OpenIE, CoreWeave (fp16) for the fact filter, no fallbacks. Plain HippoRAG does not pin a
  provider; see the README's list of differences.
- HippoRAG configuration (main.py's values): retrieval_top_k 200, linking_top_k 5, qa_top_k 5, max_qa_steps 3,
  graph_type facts_and_sim_passage_node_unidirectional, embedding_batch_size 8, max_new_tokens None,
  openie_mode online.
- One change to HippoRAG, for HippoRAG's own OpenIE only: its triple parser's ``eval()`` replaced by
  ``ast.literal_eval`` (a safety change; the README says where it matters).

    OPENAI_API_KEY=<your OpenRouter key> python run_retrieval_only.py --questions 2wikimultihopqa.json \\
        --corpus 2wikimultihopqa_corpus.json --save-dir runs/a1 [--openie <our openie json>] --out runs/a1

Options for another provider, a local server or another embedding model (defaults are the values above, so a run
with none of them is unchanged): ``--llm-base-url``, ``--llm-name``, ``--embedding-model``, ``--embedding-batch-size``,
``--corpus-len``, and the OpenRouter provider pin ``--provider-order`` / ``--provider-quantization`` (off by
default; our scored runs used ``--provider-order CoreWeave --provider-quantization fp16`` for the fact filter). The
key is read from the environment (``OPENAI_API_KEY``), never from an option. Changing the provider, its quantisation
or the models moves the result; see REPRODUCE.md, "Bring your own inference and compute".

Writes ``<out>/query_solutions.jsonl`` (``_id``, ``docs`` best first, ``gold_docs``) and ``<out>/pooled.json``.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

CONFIG = {
    "dataset": "2wikimultihopqa",
    "llm_name": "meta-llama/llama-3.3-70b-instruct",
    "llm_base_url": "https://openrouter.ai/api/v1",
    "embedding_model_name": "nvidia/NV-Embed-v2",
    "retrieval_top_k": 200,
    "linking_top_k": 5,
    "qa_top_k": 5,
    "max_qa_steps": 3,
    "graph_type": "facts_and_sim_passage_node_unidirectional",
    "embedding_batch_size": 8,
    "max_new_tokens": None,
    "corpus_len": 6119,
    "openie_mode": "online",
    "force_index_from_scratch": False,
    "force_openie_from_scratch": False,
}


def gold_docs(q: dict) -> list[str]:
    """HippoRAG main.py's ``get_gold_docs`` for 2Wiki: the question's own context paragraphs whose title is a
    supporting-fact title, each as ``title + "\\n" + " ".join(sentences)``, de-duplicated (sorted here; recall uses
    set membership only)."""
    gold_title = {item[0] for item in q["supporting_facts"]}
    return sorted({item[0] + "\n" + " ".join(item[1]) for item in q["context"] if item[0] in gold_title})


def pin_provider(order: str, quantization: str | None) -> None:
    """Add OpenRouter's provider routing to every chat completion HippoRAG makes: this provider only, no fallbacks,
    and the quantisation if given. Our scored runs pinned the fact filter this way (their harness also refused any
    reply served by another provider; this script relies on ``allow_fallbacks: false``)."""
    from openai.resources.chat.completions import Completions

    pin = {"order": [order], "allow_fallbacks": False}
    if quantization:
        pin["quantizations"] = [quantization]
    create = Completions.create

    def pinned(self, *args, **kwargs):
        body = dict(kwargs.pop("extra_body", None) or {})
        body["provider"] = pin
        return create(self, *args, extra_body=body, **kwargs)

    Completions.create = pinned


def preflight() -> str | None:
    """Return one line saying what is missing before any work starts, or None when ready."""
    import importlib.util
    import os

    if importlib.util.find_spec("hipporag") is None:
        return ("run_retrieval_only.py: HippoRAG 2.0.0a4 is not installed in this Python; install it as REPRODUCE.md "
                "step 4 says (the hash-locked files in code/)")
    if not os.environ.get("OPENAI_API_KEY"):
        return ("run_retrieval_only.py: set OPENAI_API_KEY to your OpenRouter key (any value for a local server "
                "with --llm-base-url); see REPRODUCE.md step 4")
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", type=Path, required=True)
    ap.add_argument("--corpus", type=Path, required=True)
    ap.add_argument("--save-dir", type=Path, required=True)
    ap.add_argument("--openie", type=Path, help="our OpenIE file (graph arm A1); omit for HippoRAG's own OpenIE")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--llm-base-url", default=CONFIG["llm_base_url"],
                    help="any OpenAI-compatible endpoint, e.g. a local server's http://localhost:8000/v1")
    ap.add_argument("--llm-name", default=CONFIG["llm_name"], help="the model name that endpoint serves")
    ap.add_argument("--embedding-model", default=CONFIG["embedding_model_name"])
    ap.add_argument("--embedding-batch-size", type=int, default=CONFIG["embedding_batch_size"])
    ap.add_argument("--corpus-len", type=int, default=CONFIG["corpus_len"],
                    help="the number of passages; set it when indexing a subset")
    ap.add_argument("--provider-order", default=None,
                    help="OpenRouter only: pin this provider (e.g. CoreWeave), with no fallbacks. Off by default")
    ap.add_argument("--provider-quantization", default=None,
                    help="OpenRouter only, with --provider-order: require this quantisation (e.g. fp16)")
    a = ap.parse_args(argv)
    missing = preflight()
    if missing:
        print(missing, file=sys.stderr)
        return 2
    from hipporag import HippoRAG
    from hipporag.utils.config_utils import BaseConfig

    config = {**CONFIG, "llm_base_url": a.llm_base_url, "llm_name": a.llm_name,
              "embedding_model_name": a.embedding_model, "embedding_batch_size": a.embedding_batch_size,
              "corpus_len": a.corpus_len}
    if a.provider_order:
        pin_provider(a.provider_order, a.provider_quantization)

    corpus = json.loads(a.corpus.read_text(encoding="utf-8"))
    passages = [f"{d['title']}\n{d['text']}" for d in corpus]
    qs = json.loads(a.questions.read_text(encoding="utf-8"))
    cfg = BaseConfig(**{**config, "save_dir": str(a.save_dir)})
    if a.openie:
        dest = a.save_dir / f"openie_results_ner_{config['llm_name'].replace('/', '_')}.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(a.openie, dest)
    h = HippoRAG(global_config=cfg)
    h.index(passages)
    golds = [gold_docs(q) for q in qs]
    sols, pooled = h.retrieve(queries=[q["question"] for q in qs], gold_docs=golds)
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "query_solutions.jsonl", "w", encoding="utf-8") as fh:
        for q, s, g in zip(qs, sols, golds):
            fh.write(json.dumps({"_id": q["_id"], "docs": list(s.docs), "gold_docs": g}, ensure_ascii=False) + "\n")
    (a.out / "pooled.json").write_text(json.dumps({"retrieval": pooled}, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(pooled))
    return 0


if __name__ == "__main__":
    sys.exit(main())
