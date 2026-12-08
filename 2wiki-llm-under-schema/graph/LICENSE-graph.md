# Licence of the graph in this folder

**What it covers:** `graph.tar.gz`, the LLM-built graph held to our schema: entity names, entity types and
relations for the 6,119 passages of HippoRAG 2's 2WikiMultiHopQA corpus. It holds no passage text, question, answer,
prompt or LLM reply. `run-header.json` is a record of the run and is covered by this repository's own terms.

**Licence:** Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0),
https://creativecommons.org/licenses/by-sa/4.0/

**Credit:**
- **Wikipedia contributors.** The passages the graph was extracted from are Wikipedia text (CC BY-SA).
- **2WikiMultiHopQA:** Xanh Ho, Anh-Khoa Duong Nguyen, Saku Sugawara and Akiko Aizawa, "Constructing A Multi-hop QA
  Dataset for Comprehensive Evaluation of Reasoning Steps", COLING 2020. The corpus is the one HippoRAG 2 distributes
  for this dataset.

**Built with Llama.** The graph was extracted with Llama 3.3 (`meta-llama/llama-3.3-70b-instruct`). Llama 3.3 is
licensed under the Llama 3.3 Community License, Copyright © Meta Platforms, Inc. All Rights Reserved.

**Changes:** entities and relations were extracted from the passages by the LLM and kept only where they fit the
schema's types and predicates. Each relation records whether its evidence was found in the passage
(`evidence_check`).
