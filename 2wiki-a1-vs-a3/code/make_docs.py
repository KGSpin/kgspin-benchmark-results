"""Write kgspin-core's ``docs.json`` and one text file per passage, for REPRODUCE.md step 2.

    python make_docs.py --corpus 2wikimultihopqa_corpus.json --core <kgspin-core checkout> \\
        --python <kgspin-core>/.venv/bin/python --out work/ [--person-titles persons.json]

For each passage, in corpus order:
- ``doc``: HippoRAG's chunk key, ``"chunk-" + md5(f"{title}\\n{text}")``, so the engine's output files carry the name
  ``code/convert_to_openie.py`` looks for;
- ``path``: ``work/passages/<doc>.txt``, holding the passage's ``text`` only. The title is not written into the file:
  it is passed as the subject (below), as in our runs;
- ``out``: ``work/out/<flow>/<doc>`` is set per flow by the runner command in REPRODUCE.md; here it is
  ``work/out/<doc>``;
- the subject: ``main_entity`` is the title minus a trailing parenthetical. ``main_entity_alias`` is the title's
  last word, only for titles listed in ``--person-titles`` (a JSON list of titles) and only when that word is an
  alphabetic token of at least 3 letters and not a numeral or an ordinal (the rule of the deterministic extraction
  demo, kgspin-examples ``extract-demo``). Without ``--person-titles``, no passage has an alias; see
  REPRODUCE.md, "Known difference";
- the check before running: kgspin-core's own matcher (``kgspin_core.flow.protagonist.find_in_text``), run in
  kgspin-core's Python, decides whether the text writes the name or its alias. If not, the passage gets
  ``no_protagonist: true`` instead of a subject.

Prints counts only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

_ROMAN = re.compile(r"^M{0,4}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$")
_ORDINAL = re.compile(r"^(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|"
                      r"\d+(st|nd|rd|th))$")
PRECHECK = ("import json, sys\n"
            "from kgspin_core.flow.protagonist import Declaration, find_in_text\n"
            "items = json.load(open(sys.argv[1], encoding='utf-8'))\n"
            "print(json.dumps([i['doc'] for i in items if find_in_text(open(i['path'], encoding='utf-8').read(), "
            "Declaration(name=i['main_entity'], aliases=tuple(i['aliases'])).names)]))\n")


def usable_alias(x: str) -> bool:
    t = str(x).strip()
    return t.isalpha() and len(t) >= 3 and not (t.isupper() and _ROMAN.match(t)) and not _ORDINAL.match(t.lower())


def subject_name(title: str) -> str:
    return re.sub(r"\s*\([^()]*\)\s*$", "", title).strip() or title


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, required=True)
    ap.add_argument("--core", type=Path, required=True)
    ap.add_argument("--python", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--person-titles", type=Path)
    a = ap.parse_args(argv)
    corpus = json.loads(a.corpus.read_text(encoding="utf-8"))
    persons = set(json.loads(a.person_titles.read_text(encoding="utf-8"))) if a.person_titles else set()
    (a.out / "passages").mkdir(parents=True, exist_ok=True)
    items = []
    for d in corpus:
        doc = "chunk-" + hashlib.md5(f"{d['title']}\n{d['text']}".encode("utf-8")).hexdigest()
        path = a.out / "passages" / f"{doc}.txt"
        path.write_text(d["text"], encoding="utf-8")
        name = subject_name(d["title"])
        words = name.split()
        aliases = [words[-1]] if d["title"] in persons and len(words) >= 2 and usable_alias(words[-1]) else []
        items.append({"doc": doc, "path": str(path.resolve()), "out": str((a.out / "out" / doc).resolve()),
                      "main_entity": name, "aliases": aliases})
    check = a.out / "precheck-items.json"
    check.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([str(a.python), "-c", PRECHECK, str(check)], cwd=a.core, capture_output=True, text=True,
                       env={"PYTHONPATH": str(a.core / "src"), "PATH": "/usr/bin:/bin"})
    if r.returncode != 0:
        print(r.stderr[-2000:], file=sys.stderr)
        return 2
    found = set(json.loads(r.stdout.strip().splitlines()[-1]))
    docs = []
    for i in items:
        e = {"doc": i["doc"], "path": i["path"], "out": i["out"]}
        if i["doc"] in found:
            e["main_entity"] = i["main_entity"]
            if i["aliases"]:
                e["main_entity_alias"] = i["aliases"]
        else:
            e["no_protagonist"] = True
        docs.append(e)
    (a.out / "docs.json").write_text(json.dumps(docs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"passages": len(docs), "with_subject": len(found), "with_alias": sum(bool(i["aliases"]) for i in items),
                      "no_subject": len(docs) - len(found)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
