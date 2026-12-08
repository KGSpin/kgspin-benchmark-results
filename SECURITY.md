# Security policy

## Reporting a vulnerability

Please report security issues privately to **security@kgspin.pro**. Do not open a public
issue, pull request or discussion for a suspected vulnerability.

Include, where you can:
- the affected repository and the commit hash or tag;
- what the issue is and what an attacker could do with it;
- steps to reproduce, or a proof of concept;
- whether you believe it is already public.

What happens next:
1. We acknowledge your report.
2. We confirm or rule out the issue and tell you which.
3. If confirmed, we prepare a fix, agree a disclosure date with you, and credit you in the release notes unless you
   ask us not to.

Please give us a reasonable chance to fix the issue before you disclose it.

## What this repository is

Documentation, result tables, a published graph and the scripts that reproduce the results. It is not a library and
is not published on PyPI. Fixes are made on `main` only.

## Trust boundary: third-party software and models

The scripts install and download third-party material at run time; none of it is part of this repository or reviewed
by this project (the items, with their sources and licences, are listed in `NOTICE`):

- **HippoRAG** is installed from its PyPI wheel, pinned by sha256, with a hash-locked environment.
- **NV-Embed-v2** is downloaded from Hugging Face at a pinned revision. HippoRAG loads it with `trust_remote_code`,
  so the model repository's own Python code runs on your machine. Keep the pinned revision, or review the code at any
  other revision before you load it.
- **The LLM** is called through an API with a key you supply. Keep the key in the environment or a secret store, not
  in a file in this repository.

## Scope

In scope: the code and files in this repository on `main`. Out of scope: third-party software, models and data, and
vulnerabilities in dependencies that are already reported upstream (report those upstream; tell us if our pinned
version is affected).
