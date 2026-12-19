# Reproducing each row

Every step uses public software and public data. The earlier configuration's row is the one row we have not re-run
from the public files (step 2).

**You need:**
- **two Python environments:** Python 3.11+ with [uv](https://docs.astral.sh/uv/) for kgspin-core (steps 2–3), and
  Python 3.10 for HippoRAG 2.0.0a4 (step 4);
- **one NVIDIA GPU for step 4:** about 28 GB of GPU memory at peak; we used a 48 GB L40S;
- **an OpenRouter key for the LLM calls,** or another OpenAI-compatible endpoint (see "Bring your own inference and
  compute").
- **platforms:** tested on macOS (Apple silicon). On Linux, the install and quickstart are checked on Ubuntu in CI, and
  parts of the pipeline have run on cloud Linux machines. Linux and Windows should work but are untested end to end.

**The smoke test:** `code/smoke/smoke.sh` runs every step below on 60 passages and 20 questions, outside the main set.
`SMOKE.md` lists what it found and what it cost.

## 1. Get the data

From the Hugging Face dataset `osunlp/HippoRAG_2`, at revision `5ec05b38deecc3318bb432c69865959c56058990`, take:
- `2wikimultihopqa.json` (1,000 questions);
- `2wikimultihopqa_corpus.json` (6,119 passages).

This folder contains no question, passage or gold answer.

Write the corpus as JSON Lines, one `{"title", "text"}` per line, in the corpus file's order. That file is the
`--passages` input of step 3.

## 2. Build our graph

**Inputs:**

| input | where | pin |
|---|---|---|
| engine | kgspin-core, tag `v0.3.0` (our pin was commit `acf9c2553dd4fb2da50454d8cb9ff7ee355a856b` of our private history) | see "About the engine" |
| engine's sibling packages | kgspin-errors, tag `v0.1.0`, and kgspin-interface, tag `v0.59.0`, cloned next to kgspin-core (our pins were private commits `5b244e3a` and `f016cb17`) | kgspin-core's `uv sync` installs them from `../kgspin-errors` and `../kgspin-interface` |
| runner | `scripts/spec/run_v63_extract.py` in that checkout | sha256 `09310607…a0b4` (`093106072616732aaca6d2483babff1eaafd663b9343fd35f2560e6b4546a0b4`); our private copy differs (`9140564f…`): the public tree loads the engine's relation-model defaults where the private file names the GLiREL tool |
| bundle definitions, genre, flows | kgspin-blueprint, tag `v0.1.0` (its `main` no longer holds these files) | the files below, at that tag |
| bundle | kgspin-blueprint `examples/twowiki-sr.v6.3.48.compiled.json` (v8b-sr) | sha256 `8bc156abe20d053e1481bbe02ef6016ebf42e3eaaf9acfbc6e672122d65a3387` |
| genre | kgspin-blueprint `references/genres/news_article.GENRE-v6.3.yaml` | sha256 `afc228bb0dfd443fd47c72d7cbe805f3d0de0fd71c8d474f3fa5aa9119e7d654`, the file our run used; the public file (kgspin-blueprint `v0.1.0`) is `061eb0550a8b22a7a347df33d45a33fabc4f0a1d979995b9e8677c483bf6caf8`, differing only in comments and its free-text `ingest.note` |
| flows | kgspin-blueprint `references/flows/discovery_deep.FLOW-v6.3.yaml` and `fan_out_deep.FLOW-v6.3.yaml` | sha256 `d94ad8a2…`, `db032440…` |

**About the engine:** our graph was built on kgspin-core `c6f8c7cce47e31e154ee52d6cea68cebbfb1cad6`, an ancestor of
`acf9c255`. The commits between them change comments, docstrings and strings that do not reach the output.
The public release is kgspin-core `v0.3.0`. It differs from `a3e4dcc5`, the tree our graph was rebuilt on, in text
(the holder's name, the README, the package description and the changelog) and in one engine fix: web and e-mail
addresses are left out of a lower-case count, and, on the LLM path only, a filer's defined short name is bound to the
filer. The run records show that fix
changes none of our graph's refusals. From `acf9c255` to `a3e4dcc5` the runner is unchanged (same sha256), and the
one change to engine code is in `kgspin_core/flow/agentic_bindings.py`, which binds the LLM
flow of `../2wiki-llm-under-schema/`. Our graph was rebuilt on the public export tree made from `a3e4dcc5`, with
the published bundle, genre and flow files, the same subjects and passage texts as our run, and the steps of step 2
and step 3. Every passage's output in both pipelines was identical to our run's, and the converted input was our
graph's byte for byte (sha256 `951dff55…4950`). The commit ids in this section and in the run records (`c6f8c7cc`,
`59849148`, `acf9c255`, `a3e4dcc5`, `9f2eea94`, `f11eec0b`) are commits in our private development history, kept as
the record of what each run used; the public repositories start from fresh commits and do not contain them.

**Where to get the flows:** from the public kgspin-blueprint repository (<https://github.com/kgspin/kgspin-blueprint>),
folder `references/flows/`.

**About the flows:** the public flow files are generated from the ones we ran (sha256 `2b6ca42c…`, `7a3e86ec…`). Parsed,
they are equal to them key for key, including `self_reference_key: true` on the step that records each passage's
aliases (`register_doc_aliases`). That setting governs how the self-reference words are resolved. Use these files,
not kgspin-core's test fixtures in `tests/fixtures/flows/v63/`, which are an earlier version without that setting.
The deterministic extraction demo (kgspin-examples, <https://github.com/kgspin/kgspin-examples>, folder
`extract-demo`, tag `v0.1.0`) runs these same flow files by default (it can also run an agentic
flow, which calls an LLM, on request).

**About the bundle:** the shipped bundle is a recompile of the one we benchmarked (`eec4d2be…8fe5`). The two gave
identical graphs, in both pipelines, on all 851 2Wiki training passages we checked them on. We have not compared
them on the 6,119 passages of this corpus.

**Install the engine:** clone kgspin-errors, kgspin-interface, kgspin-core and kgspin-blueprint
(`https://github.com/kgspin/<repository>.git`) side by side, each
at the tag above, then run `uv sync` in kgspin-core. That gives `kgspin-core/.venv`, Python 3.11+. For the LLM
row in `../2wiki-llm-under-schema/`, run `uv sync --extra openai` instead. Without that extra the LLM flow runs with
no LLM and empty outputs.

**Environment:**

    KGSPIN_INFERENCE_BACKEND=torch-cpu PYTHONHASHSEED=0 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4

These are the same settings the deterministic extraction demo (kgspin-examples, `extract-demo`) uses.

**The subject of each passage:**
1. **Name:** the passage's title, minus a trailing parenthetical: *The Adventurer (magazine)* gives *The
   Adventurer*.
2. **Alias:** person titles of two or more words also carry their last word as an alias. See "Known difference"
   below for which titles count as person titles.
3. **Check before running:** kgspin-core's own matcher (`kgspin_core.flow.protagonist.find_in_text`) checks whether
   the passage writes the name or its alias.
   - If it does, the passage runs with the subject: `main_entity`, plus `main_entity_alias` when there is one.
   - If not, the passage runs with `no_protagonist: true`. This applied to 1,419 of the 6,119.
4. **Fallback:** a passage whose output says `run_refused` is run again with `no_protagonist: true`. This applied to
   322 passages in `discovery_deep` and 139 in `fan_out_deep`.

`extract-demo/demo.py` in kgspin-examples (tag `v0.1.0`) runs the same sequence on eight passages:
the check before running, the refusal fallback, and the merge.

**`docs.json`:** `code/make_docs.py` writes it, with one text file per passage, and runs the check before running:

    python code/make_docs.py --corpus 2wikimultihopqa_corpus.json --core kgspin-core \
        --python kgspin-core/.venv/bin/python --out work/ [--person-titles persons.json]

It is a JSON list with one object per passage:
- `doc`: the passage's chunk key, `"chunk-" + md5(f"{title}\n{text}")`;
- `path`: a file holding the passage's `text` only. **The title is not written into the file;** it reaches the
  engine as the subject. Our runs did this, and writing `title + "\n" + text` into the file gives a different graph;
- `out`: that passage's output folder;
- then either `main_entity` (with `main_entity_alias` when there is one), or `no_protagonist: true`.

**Each pipeline needs its own output folders:** the two pipelines write the same file names. Make one copy of
`docs.json` per pipeline, with `out` set to `out/discovery_deep/<doc>` and `out/fan_out_deep/<doc>`.

**The command, once per pipeline.** One process runs every passage:

    cd kgspin-core
    KGSPIN_INFERENCE_BACKEND=torch-cpu PYTHONHASHSEED=0 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 \
    .venv/bin/python scripts/spec/run_v63_extract.py --docs docs-discovery_deep.json \
        --native ../kgspin-blueprint/examples/twowiki-sr.v6.3.48.compiled.json \
        --genre ../kgspin-blueprint/references/genres/news_article.GENRE-v6.3.yaml --flow discovery_deep \
        --flow-dir ../kgspin-blueprint/references/flows --out out/discovery_deep --docs-results results.json \
        --allow-model-download

The process exits with code 4 when any passage was refused (`run_refused` in its output). That is expected: run those
passages again with `no_protagonist: true` (step 4 of the subject rule above), into the same folders, and the later
output replaces the refused one. Run `fan_out_deep` the same way. The engine writes each passage's output as
`out/<pipeline>/<doc>/<doc>-output.json`.

**Known difference: the surname alias.**
- In our run, a title counted as a person title when our earlier extraction had typed it as a person. Its last word
  was used as the alias, even when that word was "II" or "Jr." (79 passages).
- That typing is not published, so this step cannot rebuild exactly the aliases we used.
- The deterministic extraction demo uses a stricter rule: the alias is used only when it is an alphabetic word of
  at least 3 letters that is not a numeral or an ordinal.
- A rebuild with the demo's rule can differ from our graph on passages whose aliases differ.

**The earlier configuration's row (85.2)** used bundle v8b, sha256
`773125b12488c315f47121498b212856537e58f15b47b2f4a235c174bafeac7f`, with no subject passed and no self-reference
words. That bundle is published: kgspin-blueprint `examples/twowiki.v6.3.48.compiled.json` (tag `v0.1.0`) is
the file the row ran, byte for byte. Step 2 applies with that file as `--native` and `no_protagonist: true` for every
passage in `docs.json`; our run did this, so no passage was refused and run again. The environment, runner flags,
genre and flow files are the ones above. Steps 3 to 5 apply to it unchanged. We have not re-run this row from the
public files, and the release engine fix (see "About the engine") was checked against the 86.4 row's run records
only.

## 3. Convert our graph into HippoRAG 2's input

    python code/convert_to_openie.py --passages corpus.jsonl \
        --flow out/discovery_deep --flow out/fan_out_deep \
        --out ours/openie_results_ner_meta-llama_llama-3.3-70b-instruct.json

`--flow` takes each pipeline's output folder, either as the engine writes it (`<doc>/<doc>-output.json`) or flat
(`<doc>-output.json`). The rules are in the script's header, including one silent drop: a triple whose end has an empty normalised name,
such as a name written only in a non-Latin script, is dropped.

**Check:** from our saved engine outputs, the script reproduces both scored inputs byte for byte:

| configuration | sha256 | triples |
|---|---|---|
| title configuration (the 86.4 row) | `951dff553ddd54bacf2d62294c77f2f5928b888ef15e8c5a09010bc185ed4950` | 22,220 |
| earlier configuration (the 85.2 row) | `f02e74418c8ced15f58d408f4bc26709fa9d40ecc816b9cc3e6e9c775cb75ac3` | 18,735 |

## 4. Run HippoRAG 2, retrieval only

**Install HippoRAG 2.0.0a4** in a Python 3.10 environment on the GPU machine, from the hash-locked files in `code/`:

    pip install -r code/requirements-hipporag-gpu.lock.txt
    pip install --no-deps -r code/requirements-hipporag-wheel.txt   # the wheel, sha256 eee80804…a7a

A plain `pip install hipporag==2.0.0a4` fails: the wheel declares `openai==1.91.1`, which was never published on PyPI.
The lock pins the nearest earlier release, 1.91.0, as our runs did.

**No GPU of your own?** `code/modal_retrieval.py` runs the same script on one hosted L40S with Modal (see its header).
Install the Modal client first (`pip install modal`) and sign in with `modal setup`. The smoke test used it.

    python code/run_retrieval_only.py --questions 2wikimultihopqa.json --corpus 2wikimultihopqa_corpus.json \
        --save-dir runs/ours --openie ours/openie_results_ner_meta-llama_llama-3.3-70b-instruct.json --out runs/ours
    python code/run_retrieval_only.py --questions 2wikimultihopqa.json --corpus 2wikimultihopqa_corpus.json \
        --save-dir runs/hipporag --out runs/hipporag

The second command builds HippoRAG 2's own graph with its OpenIE prompts, at about USD 1.3 of LLM calls.

**About `code/run_retrieval_only.py`:**
- **Our scored runs did not use it.** They used a private harness that makes the same HippoRAG 2 calls (`index`,
  then `retrieve` with no answer reading). The script mirrors that harness, including its gold-passage rule, which is
  HippoRAG 2's own `get_gold_docs`.
- **It has since been run in full on the 86.4 row** (`PROVING-RUN.md`), once, through `code/modal_retrieval.py`
  with the provider pin below. It gave Recall@5 86.38 on the 578, the same as the 86.4 row; no question's Recall@5
  changed.
- **The provider pin is an option, off by default.** Our runs pinned the OpenRouter provider (see "Differences"
  below). Without options the script uses OpenRouter's default routing. To pin as we did, add
  `--provider-order CoreWeave --provider-quantization fp16`. Our harness also refused any reply served by another
  provider; the script relies on OpenRouter's `allow_fallbacks: false` instead.

**Each run's fact filter costs about USD 2.06 of LLM calls per 1,000 questions.** The filter's answers vary slightly
from run to run: on a fixed graph, Recall@5 moved by at most 0.09 points over four runs.

## 5. Score

    python code/score_recall.py --a runs/ours/query_solutions.jsonl --b runs/hipporag/query_solutions.jsonl \
        --pooled-a runs/ours/pooled.json --pooled-b runs/hipporag/pooled.json \
        --questions 2wikimultihopqa.json --non-temporal --k 5 --k 2

This prints Recall@5 and Recall@2 on the 578, the paired difference with its interval, and the better / worse /
tied counts. On a subset of temporal questions only, as in the smoke test, leave out `--non-temporal`.

## What has and has not been run from these public files

| step | run from the public files? | what it showed |
|---|---|---|
| 1. get the data | not by us: we used the same files by sha256 from our own copy | — |
| 2. build our graph, all 6,119 passages | yes, on the public export tree made from kgspin-core `a3e4dcc5` (same code as `9f2eea94`; the release `v0.3.0` adds an engine fix that changes no refusal in our graph's run records) with the published bundle, genre and flows, our run's subjects and aliases, on CPU | both pipelines identical to our run on all 6,119 passages, the same 322 and 139 passages refused and re-run with no subject; the subjects were our run's, not rebuilt by `code/make_docs.py` (see "Known difference") |
| 2. build our graph, 60 passages (smoke) | yes, with the published flow copies and with the flows we ran | the same HippoRAG input from both, byte for byte |
| 2. the shipped bundle against the benchmarked one | compared by us on 851 training passages, in our own checkouts | identical graphs, both pipelines (`RESULTS.md`) |
| 3. `convert_to_openie.py` | yes, on our saved engine outputs for both scored rows, and on the rebuild above | both scored inputs rebuilt byte for byte; the rebuild gives the 86.4 row's input, sha256 `951dff55…4950` |
| 4. `run_retrieval_only.py`, our graph, full corpus and all 1,000 questions | yes, once, through `code/modal_retrieval.py` on Modal, on the 86.4 row's input (`PROVING-RUN.md`) | Recall@5 86.38 on the 578, the same as the 86.4 row; 0 of 578 questions changed at Recall@5 or Recall@2 |
| 4. `run_retrieval_only.py`, HippoRAG 2's own graph | only in the smoke test (60 passages, 20 questions, on Modal) | it runs end to end; the scored numbers came from our harness |
| 4. with no cloud platform | **no** | — |
| 5. `score_recall.py` | yes, on the scored runs and on the run above | reproduces the published numbers exactly |
| the full 86.4 row, steps 2 to 5 | yes, as separate runs joined by the input file: step 2's rebuild gave the input (`951dff55…`) that step 4 then ran on | the 86.4 row's figure, 86.38; step 1 used our copy of the data, and step 2 used our run's subjects (above) |
| the 85.2 row | no: its bundle is published (kgspin-blueprint `examples/twowiki.v6.3.48.compiled.json`, sha256 `773125b1…`), but we have not re-run the row from the public files | — |
| the LLM row's runner (`../2wiki-llm-under-schema/code/`) | only in the smoke test (10 passages) | it runs, resumes, and its output converts |

## Bring your own inference and compute

Steps 2 and 3 need no GPU and no LLM: kgspin-core builds our graph on CPU. Only step 4 needs a GPU (the embedding
model) and an LLM (the fact filter, and OpenIE for HippoRAG 2's own graph).

**Another OpenAI-compatible provider, or a local server.** `code/run_retrieval_only.py` takes the endpoint and the
models as options; with none of them it runs exactly as above.

| option | default (our runs) | change it to |
|---|---|---|
| `--llm-base-url` | `https://openrouter.ai/api/v1` | any OpenAI-compatible endpoint, e.g. a local vLLM server's `http://localhost:8000/v1` |
| `--llm-name` | `meta-llama/llama-3.3-70b-instruct` | the name that endpoint serves the model under |
| `--provider-order`, `--provider-quantization` | off | OpenRouter only: pin one provider with no fallbacks. Our scored runs pinned the fact filter with `--provider-order CoreWeave --provider-quantization fp16`. |
| `--embedding-model` | `nvidia/NV-Embed-v2` | another embedding model HippoRAG 2 supports |
| `--embedding-batch-size` | 8 | lower it if the GPU runs out of memory |
| `--corpus-len` | 6119 | the number of passages, when indexing a subset |

The key is read from the environment variable `OPENAI_API_KEY` (HippoRAG 2 uses the OpenAI client), never from an
option. A local server that needs no key still needs the variable set to any value.

**GPU memory.** NV-Embed-v2 has about 7.9 billion parameters, about 16 GB of weights in 16-bit precision. Our runs used one 48 GB NVIDIA L40S. Indexing and retrieving all 6,119 passages peaked at 27.6 GB of GPU memory
(`tables/t10-retrieval-runs.csv`). We have not run on a smaller card.

**Running with no cloud platform (untested by us).** Our runs used a hosted GPU platform, but nothing in the steps
depends on it. On any Linux machine with an NVIDIA GPU of enough memory (above), CUDA, and Python 3.10, install
HippoRAG 2.0.0a4 (step 4) and run `code/run_retrieval_only.py` directly. We have not run it this way.

**Provider and quantisation move the result.** The fact filter is an LLM call, and different providers serve the
same model at different quantisations (for example fp8 or fp16), with different answers. Even on one pinned provider,
the filter's answers vary from run to run: Recall@5 moved by up to 0.09 points over four runs on one graph
(`RESULTS.md`, Variance). A different provider, quantisation, model or embedding model is a different measurement;
compare rows only when they ran on the same settings. For HippoRAG 2's own graph the LLM also builds the graph, and
two builds on one provider share only about 55% of their triples (`RESULTS.md`).

## Differences from a plain HippoRAG 2 run, disclosed

1. **Provider routing:** our LLM calls were pinned through OpenRouter's provider routing, with no fallbacks:
   - DeepInfra fp8 for HippoRAG 2's OpenIE;
   - CoreWeave fp16 for the fact filter.

   Plain HippoRAG uses OpenRouter's default routing, as does `code/run_retrieval_only.py` unless given the pin options.
2. **One change to HippoRAG,** in its OpenIE triple parser: `eval()` became `ast.literal_eval`. It affects only
   HippoRAG 2's own OpenIE.
3. **Retrieval only:** no answer reading, so no EM/F1.
4. **HippoRAG 2's graph varies from build to build** (see `RESULTS.md`). Rerunning its OpenIE gives a different
   graph; in our second build, its Recall@5 moved by +0.13 on the 578.
