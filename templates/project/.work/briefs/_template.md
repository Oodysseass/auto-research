# Brief <id>

File name: `briefs/<id>.md`, with `<id>` = `<stage>-<short-slug>`, e.g. `S4-safety-lemma`.

- stage: <playbook stage>
- request: <RQ-ID if the brief serves a request | none>
- status: <open | done | escalated | requeued>
- stage type: <literature | refine | model | properties | statements | design | proof-lemma | proof-main | attacks | exposition | report | review | other>
- assigned agent: <agent name>
- model: <model ID>
- effort: <low | medium | high | xhigh | max>
- artifact slug: <slug used in .work/issues/ file names>
- artifact files: <comma-separated paths of the artifact's files>
- claims: <C-IDs the artifact states or proves | none>
- critical: <yes | no>  (main theorem, design, or final deliverable)
- main theorem: <yes | no>
- gates: <from the playbook stage, e.g. G0, G1, G2[assumption-auditor proof-checker], G3>
- depth: <light | standard | thorough>  (review depth of the thread; review-gates skill)
- base: <project>+<.work> revision at the thread start (`repos.py rev`)
- depth from round: <only when a brief with review rounds changes depth: the first round at the new depth>

## Goal

<One or two sentences. What must exist when this brief is done.>

## Inputs

- <file path>: <why it is needed>

## Output

- <file path>: <format, e.g. LaTeX section, issue JSON, markdown notes>

## Acceptance criteria

Each criterion traces to requirement IDs (R-IDs) or claim IDs (C-IDs).

- [ ] <criterion> (R1, C3)

## Constraints

- Assumptions in force: <A1, A2>
- Style: academic-writing skill; project glossary and macros. Write in the human's style from the first draft: style
  findings come in the first review round, together with the other checks.
- Before handing over: `python3 ~/dotclaude/scripts/lint_tex.py --build --out <file>`; fix what you agree with; for a
  finding you reject, `lint_tex.py --accept <issue-id> --from <file> --reason "<why>"`. Lint is not a review round.
- Out of bounds: <anything this brief must not touch>

## Budget

Automatic. Never shown to the human. `tokens` from `python3 ~/dotclaude/scripts/budgets.py get <stage type>`.
`review_status.py` applies it: one 50% extension when the latest round raised new issues, else the loop counts as stalled.

- rounds: 5
- tokens: <from budgets.py>
- extended: no

## Review log

One row per review round. `hashes`: the output of `python3 ~/dotclaude/scripts/review_status.py .work/issues <slug> --hashes`,
taken after the round's reports are committed. It covers the artifact files, `model.md`, `glossary.md`, and the `claims.md`
entries of the claims above and their dependencies. `commit`: `<project>+<.work>` from `repos.py rev`.
`review_status.py` reads this table: keep the columns.

| round | gate | reviewer | model | commit | verdict | blocking | major | minor | hashes |
|---|---|---|---|---|---|---|---|---|---|
