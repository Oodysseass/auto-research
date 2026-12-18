---
name: academic-writing
description: Writing style for academic prose and LaTeX (papers, reports, definitions, lemmas, theorems, proofs, remarks, evaluation, research proposals and research statements). Load before drafting, editing or reviewing any such text or any .tex file.
---

# Academic writing

## Precedence

`mechanics.md` governs sentence mechanics (no em dashes, short sentences, noun-phrase headings,
macros, `\Cref`). `paper-architecture.md` governs the architecture of the paper and the shape of
statements and proofs. Where the corpus does something that `mechanics.md` forbids
(parenthetical asides, rhetorical questions, "clearly", a personified adversary),
`mechanics.md` wins.

Research proposals, problem statements, research statements and summaries of previous work
are not papers. For them, `proposals.md` governs voice and sentence shape and relaxes three
rules of `mechanics.md`, which it lists. Everything else in `mechanics.md` still applies.

On terminology, the project's own `.work/glossary.md` always wins over any global glossary.

## Which file to load

Read the files before drafting or editing, not after.

| Task | Load |
|---|---|
| Any academic prose: paper section, abstract, definition, theorem, proof, remark, evaluation, report | [mechanics.md](mechanics.md) |
| Research proposal, problem statement, research statement, previous-work summary, cover letter | [proposals.md](proposals.md), then [mechanics.md](mechanics.md) for the rules it keeps |
| Any `.tex` file | [latex.md](latex.md), plus the project's `.work/glossary.md` for macros |
| Model sections, definitions, theorems, proofs, attacks, remarks, contributions, paper structure, protocol descriptions and pseudocode (section 12) | [paper-architecture.md](paper-architecture.md) |
| Stating a lemma or theorem, writing, revising or checking a proof | the `proof-writing` skill first (finding the argument, density, kinds of proof, checks), then sections 5 to 7 of [paper-architecture.md](paper-architecture.md) |
| Writing or changing a model or an assumption, fixing theorem statements, writing an abstract or a contribution list | the `model-audit` skill first (kinds of assumption, who can break each, hypotheses that travel with results, coverage), then section 2 of [paper-architecture.md](paper-architecture.md) |
| PoW or longest-chain projects | [glossaries/backbone.md](glossaries/backbone.md) |
| Any project | `.work/glossary.md` (terms, macros, notation), if it exists |
