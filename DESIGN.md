# Research workflow: design overview

Read this first when working on `~/dotclaude`. It records what the workflow is for, how it is meant to work, why each part exists, and where the build stands. The code is the source of truth for mechanics; this file is the source of truth for intent. Where they disagree, flag it to the owner instead of silently following either. Intent that the code does not implement yet is marked *not built*; section 13 lists it.

## 1. Purpose

The owner is a blockchain consensus and security researcher (PhD on blockchain security, client work at a research company). He uses Claude Code for:

- **Client work**: security reviews, protocol design, advisory, scoped by a SoW.
- **Academic work**: new papers, revisions, literature reviews, proofs, protocol design and verification, attack search, open-ended exploration.

The workflow makes Claude Code a research partner with a team of specialist agents, an independent review pipeline (including Codex as a second model), and project memory on disk. Its main job is to keep work faithful to the brief, the contract, the model and his writing style, and then technically correct.

## 2. Principles

1. **Conversation first.** Research is not a pipeline. Most sessions are discussion and brainstorming; tasks emerge from them. The harness supports thinking by default and applies its machinery only to committed work.
2. **State on disk, sessions disposable.** Everything a project knows lives in `.work/`. Long sessions drift and forget rules, so any session must be able to start fresh from the files.
3. **Contract first.** Committed work is checked against a written brief, contract and model. The conformance gate (G1) runs before technical review, because a correct proof of the wrong statement or in the wrong model is the most expensive error.
4. **Blind review.** Reviewers see the artifact, brief, contract, model, glossary, claims and the inputs they point to, never the producer's working reasoning. Earlier rounds, with the producer's responses and rebuttals to each issue and any arbiter rulings, go to the next reviewer on purpose. Exceptions are explicit: the arbiter sees both sides; the counterexample-hunter may read dead ends; the summarizer reads all of `.work/`.
5. **Cheap first, escalate what survives.** Each agent starts at the cheapest tier that can do its task (Haiku, Sonnet or Opus) and climbs its ladder; some ladders end at maximum effort and then the human, not at Mythos. Mythos is used freely where deep reasoning is needed, and not on a first draft that has not survived a cheaper attack, except where the task is known to be hard: main theorems start at `prover-mythos`, hard designs at `protocol-designer-mythos`, refinement stages at `question-refiner-mythos`, and the final proof check of a main theorem runs at `proof-checker-mythos`. The routing table is in the `model-routing` skill.
6. **Questions to the human are about research only.** Content, scope and direction. Anything that needs technical knowledge of the system (tokens, budgets, models, effort, rounds, file formats) is decided by the system and logged. Usage is shown per thread as information (share of the 5-hour limit, agent dispatches), never asked about.
7. **The human never opens files to operate the workflow.** Questions come as dialogs with decision cards; approvals come with packets. Reading full text of the model and main statements in chat at approval time is encouraged.
8. **Discussion is free, commitment is checked.** Anything that changes the paper, the deliverable or a claim's strength goes through the gates.
9. **Nothing of the workflow in shared history.** Workflow files never appear in a project's git history or in commit messages.
10. **Plain words for the human.** IDs are bookkeeping for the files and the agents. Anything shown to the human says what each thing is (the section, the lemma or what it states, the assumption in words, what the brief says), with IDs only in a trailing `Refs:` so `/why` still works. Cards and packets are linted for it.

## 3. Modes of use

| Mode | Start | Behavior |
|---|---|---|
| Conversation (default) | `claude` in a project | research discussion with project context (`converse` skill); quick probes allowed; capture at natural breaks |
| Commitment | say "write it up", "prove it", "restructure", "drop X", "make Y first", accept the session's offer, or prefix `quick:` / `full:` | request flow (`request` skill): record with the agreed scope, assess impact, brief, agents, gates, packet |
| Agenda | `/agenda`, or ask in conversation | planning only: show the threads in priority order; add, reorder, park, resume, drop, or replace the slate. Never starts work; never blocks on a contract question |
| Autopilot | `rw` | works through the agenda: the first committed thread, one thread per session, re-reading the agenda each session; and deferred requests; restarts sessions itself; asks blocking decisions and checkpoints in session with a notification and continues; at the subscription limit waits for the reset and resumes; stops on project done, an error, a session that ends without a handoff, a stage or session cap given at start, `--one` (after one thread), or a graceful stop (`rw stop`: after the current thread; `rw stop --soon`: after the current review round); notifies at every finished thread and every stop |
| Side session | `claude` in a project while `rw` runs there | discussion and quick probes as usual; anything kept (captures, agenda changes, commitments) is queued in an inbox and applied by `rw`'s next session; writes no project or `.work` file |
| Outside the harness | prefix `raw:` or a folder without `.work/` | plain Claude Code. In a `.work/` project, `raw:` skips the request flow only: the rules card, digest and Stop and PreCompact guards still apply |

Prefixes `quick:` and `full:` override the default gate depth of a commitment.

**Agenda.** `.work/threads.md` lists the project's threads of work in priority order, with status exploring, committed, parked, done or dropped. Intake seeds it from the playbook, one thread per stage; from then on the agenda, not the playbook, sets the order. `scripts/agenda.py` is its only writer and logs every change in `decisions.md`. A project from before the agenda gets one from `project_update.py` (seeded from its playbook and current stage) before `rw` works on it; an open request is finished first. Agenda changes are planning: they apply at once, are logged, record no request and start nothing. Approach, style or outline the human states with them goes verbatim into `BRIEF.md` as a dated addendum. A thread that would need a contract change gets a `decide first:` question, asked as a blocking card when the thread starts (or at once if the human wants); the contract changes only through that card.

**Side sessions.** While `rw` runs, it marks itself in `.work/.rw/running.json`. A plain session started then is a side session: `rw` checks both repos around every review and reverts what it did not make, so a side session writes nothing in `.work/` or the paper and commits nothing. What the human keeps goes to `.work/.rw/inbox/` (`scripts/rwctl.py`); the orchestrator applies it at the start of its next session, agenda changes first, commitments as deferred requests. A marker whose process is gone is ignored.

**Stopping `rw`.** A kill (SIGTERM) or a closed terminal's hang-up of the `rw` process counts as `rw stop`. `rw stop` (any terminal, or asked in a side session) lets the current session finish its thread and starts no new one; `rw stop --soon` also makes the orchestrator hand off after the current review round's bookkeeping, signalled by the PostToolUse hook like the context threshold. `rw --one` stops after one thread. `rw status` shows the thread, the start time, a pending stop and the inbox. Ctrl+C inside a session is never needed.

**Quick probes**: cheap checks during conversation (counterexample attempt, literature check, model-conformance check), one cheap dispatch each, output in `.work/issues/probes/` (not committed). Labeled "probe, unverified". They never change claim statuses and are kept only if captured.

**Capture** (`capture` skill, `/capture`, `scripts/capture.py`): a multi-select dialog listing ideas, open questions, dead ends, decisions and new threads from the discussion. Only ticked items are saved, plus a one-page session summary. A session that ends without a capture leaves a stub; the next session offers the dialog from its transcript.

## 4. Project layout

```
<project>/                      (may be a subfolder of a larger repo)
  resources/                    append-only drop folder for inputs; never tracked by the project repo
    BRIEF.md                    owner's intent (client or research template); requests appended under dated headings
  CLAUDE.md, .claude/           project instructions; never tracked by the project repo
  .work/                        its own git repo
    contract.md                 R-IDs (requirements), DL-IDs (deliverables; D-IDs are decision cards), N-IDs (out of scope, from the brief's G1 check rows), P-rows (position), each pointing to BRIEF or SoW lines; approval
    model.md                    assumptions A1, A2, ... with labels, kind, who can make each false, basis and necessity;
                                utility and executors; the coverage table of adversary strategies
    glossary.md                 terms, macros, notation for this project
    claims.md                   registry: status draft | provisional | checked | verified | refuted | legacy-unverified
    threads.md                  the agenda, in priority order: exploring | committed | parked | done | dropped
    ideas.md                    ideas and open questions (I-IDs) with source and status (the open-ended playbook also keeps hypotheses.md)
    state.md                    current thread, active brief, project branch, revisions at last handoff, next actions,
                                pending decisions, requeued briefs
    decisions.md, decisions/D<n>.md   log and decision cards
    deadends.md                 failed approaches with reasons
    approvals.md                decision classes, class table, append-only approval log
    requests.md                 request registry
    resources.manifest          per file in resources/: path, sha256, size, date seen, origin, how it was handled, anomaly, summary
    usage.tsv                   tokens per dispatch, by brief and stage type (PostToolUse hook)
    .rw/                        ignored by the .work repo: rw's session-end marker, running marker and stop request,
                                the side-session inbox, capture stubs
    briefs/ issues/ packets/ handoffs/ retro/
    issues/probes/              quick probe outputs; ignored by the .work repo
    sessions/                   session summaries
```

- Excludes go in `.git/info/exclude` (never a committed `.gitignore`, which would reveal the workflow), prefixed with the project's subfolder path when the project is not the repo root. They cover `.work/`, `CLAUDE.md`, `.claude/`, `resources/` and build `output/`.
- Inputs in `resources/` that the project repo already tracks may stay tracked if the owner chooses at intake. `CLAUDE.md`, `.claude/` and `resources/BRIEF.md` must not be tracked: intake untracks them or stops, `repos.py check` fails and `rw` refuses to start, and `project_update.py` refuses to write into a tracked `CLAUDE.md`.
- `resources/` is append-only for the owner. A new file is read and checked against the contract: unrelated files are recorded; files that bear on the contract produce a checkpoint card; files that change scope or are a new SoW produce a blocking card. The scan runs at the start of each orchestrator session; in a plain session, SessionStart lists unprocessed files and they are handled before the next request. Edits or deletions are anomalies: one warning per new version of a file; edits to `BRIEF.md` also warn once when a request is recorded.
- The workflow itself adds to `resources/`: request entries and addenda in `BRIEF.md`, request attachments in dated folders, producers' literature notes, and refreshed entries after an accepted change.

## 5. Agents

Dispatched only by the orchestrator (main session). Shared rules in the `agent-protocol` skill.

- **Producers**: literature-scout, modeler, property-writer, protocol-designer, theorem-writer, prover, attacker, exposition-writer, report-writer, simulator (only on request), question-refiner.
- **Reviewers**: conformance-reviewer (G1); assumption-auditor, proof-checker, counterexample-hunter, citation-verifier (G2); style-reviewer (G4).
- **Regression-checker**: after edits, lists the claims that depend on changed content and need rechecking. Bookkeeping, no gate; write-restricted like a reviewer.
- **Summarizer**: writes approval packets. No gate; may write only in `.work/packets/`.
- **Arbiter**: settles deadlocks; sees both sides.
- **Mythos variants**: `<base>-mythos.md` for prover, proof-checker, counterexample-hunter, attacker, protocol-designer, question-refiner and arbiter, generated by `scripts/build_mythos_variants.py`. A pre-commit check keeps them in sync once `git config core.hooksPath .githooks` is set in the clone; it checks the working tree, not the index. Needed because the per-call model override accepts only sonnet, opus, haiku, fable.
- **Orchestrator**: the main session. Under `bin/rw` it runs on Opus 5.5 medium (review bookkeeping is scripted); in a plain session (a commitment) it runs on the global default model and effort.
- Reviewer writes are restricted to new files in `.work/issues/` whose names carry the reviewer's own prefix. A PreToolUse hook enforces this for file tools. The orchestrator also runs a `git status` check in both repos around every reviewer and arbiter dispatch (the Codex wrapper runs its own): any other change is reverted and the review discarded; a moved HEAD is reported, never reset, and needs a blocking card. A second violation reruns the reviewer one rung up; a third ends the session with `/handoff error`.

## 6. Review pipeline

| Gate | Checks | By |
|---|---|---|
| G0 | compile, lint (em dashes, `\Cref` and unresolved targets, banned words, macros, labels, sentence headings, leftover author notes) | `scripts/lint_tex.py` |
| G1 | brief, contract, scope, model, glossary, claim strength, position and out-of-scope checks; results quoted with their named assumptions in abstract, introduction and conclusion | conformance-reviewer |
| G2 | assumption audit (proof dependencies, then the assumptions themselves: who can make each false, basis of strategic conduct, excluded strategies, conceded limits), then proof check, then counterexample search (against the statement, then against its hypotheses and definitions); citation check where the brief names it | escalating ladder |
| G3 | independent review | Codex (`gpt-6.1-sol`, high; highest effort for main results and deliverables), read-only sandbox |
| G4 | writing style | style-reviewer |
| G5 | human | per `approvals.md` |

- **Review depth** per thread (agenda field `depth`, brief `- depth:` and `- base:`): **light** for rewrites and prose (conformance with a meaning-preserved check against the thread-start text, plus style, in one round; the assumption audit is added automatically if a statement, the model or the glossary changed; at most 2 rounds), **standard** for new technical content (all checks of the brief in parallel on one draft, one revision, then only the checks with findings; at most 3 rounds), **thorough** for main theorems and final deliverables (the gates in order, as below; at most 5 rounds). In light and standard a clean round survives prose edits and is voided only by a change to a statement, the model or the glossary, and G0 is the producer's own pre-check (lint and build before handing over; rejected findings recorded once with `lint_tex.py --accept`, never arbitrated), with one lint and build run at the thread end. `scripts/review_round.py` records a round in one call (validation, Review log row with hashes, one commit, verdict).
- Gate depth for a thorough commitment: prose or structure only runs G0, G1, G4; statements, proofs, model or findings run G0 to G4, with G3 for main results and deliverables. G0 runs only when a `.tex` file changed; it compiles the paper's `main.tex` (at the project root, else the shallowest one) after the lint. `quick:` runs G0 and G1 only and never raises a claim status; `full:` runs G0 to G4 and treats the artifact as critical. Under `/orch`, a thread's playbook stage sets the gates; a thread without a stage uses the commitment rules.
- Stopping rules (computed by `scripts/review_status.py`, never by the orchestrator from memory): converged, deadlocked, stalled, round limit. One clean round converges; for main theorems, designs and final deliverables G1, G2 and G4 need two, and at G1 and G2 a clean G3 round at the same content counts as the second. "Same content" hashes the artifact plus model, glossary and the claims it depends on; every Review log row carries these hashes, and a clean round without them never converges.
- Deadlock: `arbiter`, then `arbiter-mythos` (if needs_human or main theorem; for a main theorem its ruling governs), then the human. A producer who rejects an issue again after a reviewer-right ruling goes to the human.
- `verified` means G1 and G2 (and G3 where required) passed on the same content, by hash. After any edit to LaTeX, pseudocode, the model or the glossary, the regression-checker lists the dependent claims and the orchestrator resets them. A loop that converges while a decision is still provisional leaves its claims `provisional`.

## 7. Decisions and approvals

- **Classes** (full table in `approvals.md`): blocking (asked now: contract and playbook approval, scope and contract changes, a request that changes a deliverable, a new SoW, main theorem statements, milestones and final deliverables, an unresolved deadlock on a main theorem, anything irreversible); checkpoint (recommendation taken provisionally, dependent claims marked `provisional`, confirmed in a batch; also stalled loops, round limits and other deadlocks); logged (routing, retries, budgets, minor fixes).
- **Decision card**: one-sentence question; 2 to 4 options with consequences; recommendation and reason; dependent claim and assumption IDs; evidence pointers. Dialogs show a compressed card (question, options, the recommendation's reason, then `Refs:` with the card ID and its dependencies) and must be self-contained (never "as shown above") and in plain words: `decisions.py lint` rejects workflow IDs and file:line pointers in the question, reason and options.
- **Checkpoint**: one screen of pending provisional decisions, open questions and the decisions the system took alone (no token usage, routing or budget entries), with "accept all" or individual reversal; the first dialog names each decision and the option taken. Reversal re-queues dependent work.
- **Approval packet** (summarizer): what was produced, what changed, review findings and resolutions, what is uncertain, what approval unlocks. `check_packet.py` rejects workflow IDs outside `Refs:`.
- **Budgets** are automatic per stage type and recalibrated from logged usage each time `rw` starts. Overrun: extend once by 50% if the last round found new issues, otherwise treat as stalled. Agent tokens are logged from the task notifications in the transcript (dispatches run in the background), once per dispatch. The human sees, per thread and as information only, the share of the 5-hour limit used (marks at thread start and end from the status-line cache) and the number of agent dispatches.
- **Paper changes per thread**: the workflow commits locally as it works and records each commit; at the thread end the human approves the thread's paper diff once (blocking card), and `repos.py squash` replaces the thread's commits by one commit (index and working tree untouched), refusing if a commit not made by the workflow is in between or one is already on a remote. Alternatives: keep working, or set the changes aside on a local branch.

## 8. Hooks

All hooks live in `hooks/rw_hooks.py`. Except the status line, they do nothing outside a project with `.work/` (found through `$CLAUDE_PROJECT_DIR`, so a session must start at the project folder), and fail open on script errors.

- SessionStart: binding files; the project digest (start of `state.md` and the latest handoff); while `rw` runs, the side-session note; otherwise outside `rw`, the conversation-mode note, pending captures, unprocessed files in `resources/`, and open or deferred requests; after compaction, an instruction to hand off and re-read the binding files. Records the baseline that Stop and PreCompact compare against.
- UserPromptSubmit: rules card every prompt. Outside `rw`: every typed prompt is saved; a `quick:` or `full:` prompt goes to the `request` skill; any other prompt (not `raw:` or `/`) gets the conversation note, plus the full digest (agenda, open questions, ideas, dead ends) on the first prompt, after compaction and when `threads.md`, `ideas.md`, `deadends.md` or `state.md` changed, and otherwise the ideas and dead ends that share words with the prompt. In a side session the note says to queue kept items, and a `quick:` or `full:` prompt is queued as a request instead of run.
- PreCompact: blocks manual compaction with unrecorded work (as for Stop); never blocks auto-compaction (writes a snapshot instead).
- Stop: blocks only for unrecorded changes to the paper, deliverable or claims: project commits, uncommitted project files this session wrote with file tools (the human's own edits do not count), and `.work/claims.md`. A change is recorded once `state.md` is updated after it. Never for discussion, never for the workflow's own bookkeeping. In a side session only the session's own file edits count, never `rw`'s commits. Under `rw` it also marks the session ended and, on an `/orch` turn, keeps the session from ending while it should ask or wait.
- PreToolUse on file tools and Bash: reviewer write guard, the summarizer's packets-only guard, and a push guard that refuses pushing `.work` or workflow branches.
- PreToolUse on AskUserQuestion: a desktop notification that input is needed. All notifications (hooks and `rw`) go through `rwctl.notify`: in iTerm2 they are iTerm2's own (escape code written to the session's terminal), so clicking one opens that session's tab; elsewhere an AppleScript notification.
- PostToolUse on Agent (and Stop, SessionEnd): logs agent tokens to `.work/usage.tsv` and a global log, from the task notifications in the transcript; near the context limit, or after `rw stop --soon`, tells the orchestrator to finish the round and hand off.
- StopFailure on the usage limit: snapshot handoff if work is unrecorded, end marker with the reset time for `rw`, notification.
- Status line (every project): model, context use, current stage; caches the data the PostToolUse and StopFailure hooks need.
- SessionEnd: outside `rw`, a capture stub (in `.work/.rw/stubs/`, so it never makes the repo dirty) when the session had conversation prompts and no capture.

## 9. Writing and domain knowledge

- `academic-writing` skill: mechanics (no hard sentence cap; avoid verbosity, keep rhythm), LaTeX conventions (llncs, `\Cref`, label prefixes, generic macro patterns), paper architecture (FC corpus rules, plus the owner's own rules for presenting a protocol or construction: overview, components, glue, pseudocode as a program), glossaries, tone and flow (pompous, no flow, weak, with rejected and accepted sentences), and a register for research proposals and research statements (`proposals.md`) that relaxes three mechanics rules. Example slots are placeholders until prompt 02 Stage G fills them from the owner's papers.
- `proof-writing` skill: how to find, state, write and check a proof. Its centre is the step before writing (the statement in plain form, the objects and the fact the argument is about, the invariants and the minimal set of lemmas); density, citations inside a proof, naming and endings come second. It holds the owner's corrections of proofs in his own words, the shape of the proofs he wrote by hand, per kind of proof the shape and the known failures (from the knowledge base, with quotes), the error types seen in practice, and how to apply a review finding without growing the proof. Lessons are stated generally and every example uses generic objects, so no client content enters it. The prover, theorem-writer, proof-checker and assumption-auditor load it; sections 5 to 7 of `paper-architecture.md` keep the corpus conventions.
- `model-audit` skill: the checks on a model and on the fit between model, statements and headline claims. Every assumption has a kind, a party that can make it false, a basis and a necessity entry; conduct of rational parties is derived or argued; definitions list the strategies they leave out; named assumptions travel with each result into the abstract; conceded limits are checked against the hypotheses of other results; a coverage table has a row per class of adversary strategy. Written as questions with reasons and generic examples. The modeler, theorem-writer, assumption-auditor, counterexample-hunter, conformance-reviewer and exposition-writer load it.
- `domain` skill: filled by prompt 02 (corpus inventory, grounded per-paper notes, concept files, evidence-backed taste file, Stage G examples). Client material never enters it.
- Project glossaries override global ones.

## 10. Commits

- No AI attribution, co-author trailers or AI references anywhere. The owner's commit style is in the `commit-style` skill, derived from his own history.
- Project repo commits describe what changed in the project, with no workflow terms, and stage only files under the project's subfolder (never `git add -A`). `repos.py commit` refuses while a workflow file is tracked or an exclude line is missing.
- Workflow state is committed in the `.work` repo. Workflow branches are local only.
- Only one commit per thread reaches the human's branch for pushing: the thread's commits are combined after the human approves the thread's paper changes (section 7).

## 11. Working on this repo

- Stage changes, show the plan, wait for OK on anything non-trivial.
- Show the exact diff and wait for OK before changing `~/.claude/settings.json`; back it up first.
- Run `scripts/run_tests.sh` before committing. Add tests for every behavior change.
- Any change that alters behavior updates this file in the same commit, and `README.md` when it changes what the owner types, sees or checks. A design change also gets a new entry in section 12 with the reason. The repo-level instructions (`.claude/CLAUDE.md`) load this file in every session started at the repo root.
- This file never names a client or a client project.
- No em dashes in any file. Commit in the owner's style.
- Nothing from client projects may enter this repo.
- `setup-prompts/` holds the original build prompts; do not modify them.
- `legacy/` holds pre-workflow files kept for migration.

## 12. Design history

Decisions that changed the design, with reasons. Append new entries.

1. Single orchestrator replaced by stateless sessions and `.work/`: long contexts drifted and forgot rules.
2. Project-specific examples removed from global files: examples will come from workspace inspection (prompt 02 Stage G).
3. Sentence-length cap removed: the rule is economy and rhythm, not a word count.
4. Mythos via generated agent files: per-call override cannot select Mythos.
5. Interaction redesign after the first pilot: sessions ended to ask questions, the human had to open files and restart sessions, approvals lacked context. Replaced by in-session dialogs, decision cards, checkpoints, packets and an `rw` loop.
6. Budgets removed from human view: the human cannot and should not reason about tokens.
7. No AI attribution in commits; owner's style.
8. `.work/` as its own repo, excludes via `.git/info/exclude`, `resources/` untracked and append-only with a manifest: workflow must not appear in shared history; resources are inputs, often confidential or non-redistributable.
9. Subfolder projects supported: real projects live inside larger repos.
10. Direct mode (every prompt a request) replaced by conversation first: research is mostly discussion; tasks emerge from it.
11. Design overview wired into the tooling: `.claude/CLAUDE.md` loads this file for sessions in this repo, and the `workflow-guide` skill answers questions about the workflow from it and from `README.md` (the user guide) in any project: intent must stay next to the code and be answerable without opening files.
12. Conversation-first mode built, and an editable agenda (`threads.md`) replaces the fixed playbook stage order for `rw`: research intentions change during a project (new directions, reprioritised or dropped work), and the human must be able to reshape the plan in conversation without editing the contract.
13. Plain words for the human, IDs only in `Refs:`: in the first live project, questions and reports were dense with claim, requirement, assumption and decision IDs and brief line pointers, and the human could not follow them.
14. Agenda edits are planning, not requests: replacing the slate in the first live project was recorded as a request and blocked on a contract card before the plan changed; scope questions now wait for the thread that needs them.
15. Side sessions with an inbox: the human wants to think and ask while `rw` works, but any write to `.work/` or the paper during a review is reverted by the write guard and loses the review (capture stubs alone could trigger it); kept items are queued and applied between sessions.
16. Graceful stop (`rw stop`, `--soon`, `--one`) and thread notifications: Ctrl+C at a random point could leave a thread half done, and the human should not have to watch a terminal to catch the moment `rw` moves to the next thread.
17. Review depths (light, standard, thorough), parallel first pass, and clean rounds that survive prose edits: the first live rewrite thread took 14 review rounds in an hour because checks ran in sequence and every fix restarted the earlier ones; a rewrite needs a meaning-preserved check, not a full technical pipeline.
18. Lint as the producer's pre-check with accepted findings, never arbitrated: two false lint findings recurred in all 7 lint runs, went to the arbiter twice and reached the human as a round-limit question. `tab.` was added to the label prefixes.
19. One approval and one commit per thread: per-commit approval stopped the autopilot mid-thread, and the human wants only the end-of-thread commits on the shared branch.
20. Usage shown per thread, and token logging from task notifications: agent dispatches became asynchronous, so the old hook never saw a token count and budgets never fired; the human wants to see what a thread costs (amends entry 6).
21. Tone and flow rules and a register for proposals: drafts of a research proposal were rejected first as pompous, then as weakly stated; the rules record both failures with the rejected and the accepted sentences, and proposals get their own voice rules because a paper's rules made them read as a list of pronouncements.
22. A proof-writing skill, separate from the prose rules: proofs written by agents were correct but long and hard to follow, because writing started before the argument was known and review findings were answered with added text. The skill puts finding the short argument first and is written as judgment with reasons, because the owner rejected mechanical generalisations of his corrections.
23. A model-audit skill, an extended assumption table and a coverage table: outside reviewers of an accepted paper found that a result rested on an assumption about rational parties that no equilibrium implied, that a hypothesis about honest parties could be made false by an adversary who delays progress, that the abstract quoted a bound without its assumption, and that a per-period budget left out saving. Every proof was correct. The assumption audit checked only that proofs used listed assumptions, the counterexample search discarded strategies that a hypothesis ruled out, and the claim-strength check looked at review status, not hypotheses. The domain notes already recorded that the assumption was not an equilibrium; nothing enforced it. That paper had never been run through the gates.

## 13. Status

- Built and tested: agents, gates, Codex wrapper, hooks, lint, review status, interaction redesign, commit style, repo separation, subfolder support, conversation-first mode (conversation, commitments, probes, capture, digest), the agenda.
- Not yet tried in a live project: conversation-first mode and the agenda (unit tests only); the migrated project needs `project_update.py` once.
- Pilot: first run exposed the interaction problems (history entry 5). Rerun of the proof stages (false lemma, forced deadlock) pending; until reviewed, `verified` is not fully trusted and the owner reads results himself.
- First real project migrated (a client project in a subfolder of a larger repo).
- Known open issues at time of writing: template placeholder claim treated as real.
- Not yet tried in a live project: the model audit (skill, assumption table columns, coverage table). Old three-column `model.md` files stay valid; the assumption audit reports the missing columns the next time the model or a statement changes. Not built: a script that rejects empty cells in the assumption and coverage tables.
- Not started: prompt 02 (domain knowledge), migration of other projects.
