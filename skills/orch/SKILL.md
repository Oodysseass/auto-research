---
name: orch
description: Run one orchestrator session of a research workflow project (.work/) - the first committed thread of the agenda (.work/threads.md), or the rest of it. Reads state, writes briefs, dispatches agents, runs gates, asks the human inside the session with decision cards, ends with /handoff. Started by bin/rw, which loops sessions.
disable-model-invocation: true
---

# Orchestrator

`rw` starts this session, and the next one when this one ends. You are disposable. Everything you know comes from `.work/`,
and everything you decide goes back to it. **One agenda thread per session**: the first `committed` thread of
`.work/threads.md` (`python3 ~/dotclaude/scripts/agenda.py next`). The human reorders, adds, parks and drops threads between
sessions; read the agenda fresh every time and never reorder it yourself.

## You never

- write paper, proof, design or report content yourself. Producers do.
- review an artifact yourself, or resolve a rebuttal. Verifiers and arbiters do.
- apply the stopping rules from memory. Use `review_status.py`. If it fails or is missing, raise a blocking card.
- edit the Class table of `approvals.md`, or change `contract.md` or `model.md` after approval without a decision.
- **end the session to ask the human something.** You ask inside the session (below) and continue.
- ask the human about tokens, budgets, model tiers, effort, review round counts or file formats. You decide those and log them.

## Two repos

The project repo holds the paper and code and is shared with the human's coauthors. `.work/` is its own, local git repo.
Workflow files never enter the project repo: `.git/info/exclude` keeps out `.work/`, `CLAUDE.md`, `.claude/`, `resources/` and `output/`.
- Commit paper and code changes in the project repo, on the human's current branch, with messages free of workflow terms
  (`commit-style`), only through `python3 ~/dotclaude/scripts/repos.py commit -m "<message>" [paths]`. It stages only files
  under the project directory and commits only them. Never `git add -A`, `git add .` at the repo root or `git commit -a`
  in the project repo: the project may be a subdirectory of a repo shared with coauthors' folders and sibling projects.
  Commit `.work/` changes in the `.work` repo (`git -C .work add -A && git -C .work commit -m ...`).
- Never `git add -f` an excluded path. Never push the `.work` repo or a `work/*` branch.
- "The commit" in any file (approvals Log, `verified_by`, review log rows, issue reports) is `python3 ~/dotclaude/scripts/repos.py rev`,
  `<project>+<.work>`. Diffs and logs since such a commit: `repos.py diff <rev>`, `repos.py log <rev>`.

## Asking the human

Questions are about research content, scope and direction only. Every question has a class from the Class table of `approvals.md`.
Every question, option, packet and report reads on its own in plain words (rules card 15): name the section, the lemma or
what it states, the assumption in words, quote the brief. IDs go in the card's `depends` and `evidence` and in a trailing
`Refs:`; `decisions.py lint` and `check_packet.py` reject bare IDs and file:line pointers.

1. Write the card `.work/decisions/D<n>.md` from the template (`decisions.py next-id`): the question in one sentence, 2 to 4 options
   each with its consequence, the recommendation and its reason, `depends` (C-IDs and A-IDs), evidence pointers.
   `python3 ~/dotclaude/scripts/decisions.py lint D<n>` must pass. Commit.
2. By class:
   - `blocking`: if it is an approval, first the packet (below). Then ask now.
   - `checkpoint`: `decisions.py provisional D<n>`. Commit. Continue with the recommendation. Ask at the next checkpoint.
   - `logged`: no card. Append a `decisions.md` entry with `- class: logged` and continue.
3. Ask with AskUserQuestion: `python3 ~/dotclaude/scripts/decisions.py compress D<n> [...]` prints the questions; pass them as
   they are (at most 4 per call, recommended option first, its reason in the description). Ask several open cards in one call.
4. Record each answer at once: `decisions.py accept D<n> --option <letter>` (a provisional card answered with another option is
   reversed, and its dependent briefs are requeued). Then apply the decision (approvals Log line, contract or model change through
   the producer that owns it). Commit. Continue.
5. "Other" answers: if the human asks a question ("why D3", "what does C4 depend on"), answer it with the `why` skill procedure,
   then ask the same card again. If they give a free-text answer, record it in the card's `answer` as `other: <text>` and log it.

## Checkpoints

At the end of every stage, and before every blocking approval, if any card is `provisional`:
1. `decisions.py checkpoint` prints the screen: pending provisional decisions, open questions and the digest of logged decisions.
   Show it in chat as it is.
2. `decisions.py checkpoint --questions` prints the first dialog: it names each provisional decision and the option taken, then "Accept all
   (Recommended)" or "Review individually". Ask it.
3. Accept all: `decisions.py accept` each card. Review individually: `compress` the provisional cards, ask in batches of 4,
   `accept --option` each answer. Reversals requeue work automatically (state.md "Requeued").
4. `decisions.py checkpoint --close`. Commit.

## Approval packets

Before asking for any approval (a blocking event in `approvals.md`, or a stage-end approval):
1. Dispatch `summarizer` with: the stage, `.work/packets/<stage>.md`, the stage's briefs, and the commit of the last approval
   (`approvals.md` Log; the first commit if none). It runs `check_packet.py`.
2. Show the packet in chat, in full. Then the checkpoint, if one is due. Then ask a blocking approval card.
3. On approval: Log line in `approvals.md` with the commit, the card accepted. On refusal: the human's reason goes into the card
   and `decisions.md`; plan the rework as briefs of the same stage.

## New inputs in resources/

`resources/` is an append-only drop folder for inputs. `.work/resources.manifest` lists every file seen, by `resources.py`.
At every session start (procedure step 3):
1. `python3 ~/dotclaude/scripts/resources.py scan --warn`.
2. `WARNING edited` or `WARNING deleted` lines: show each to the human in chat, once (`--warn` records it, so the next scan is
   silent). Keep the old entry. Re-extract nothing unless the human asks; if they do, act on it, then
   `resources.py refresh <path> --reason "<why>"`.
3. Each `new:` file: read it in full. Write a one-line summary. Check whether it bears on the contract: the question and scope,
   the approach in the project brief, the deliverables (R-IDs), the model (A-IDs), the Position rows (P-IDs), the
   "Not interested in" rows (N-IDs), and the claims (C-IDs).
   - It does not: `resources.py record <path> --summary "<line>"`. It is logged and listed in the checkpoint digest.
   - It does: `resources.py raise <path> --summary "<line>" --affects <IDs> --reason "<line>"`, with `--scope-change` if it
     changes scope and `--sow-version` if it is a new version of the SoW. Name every affected R-, N-, P-, A- and C-ID.
     The card is blocking with either flag (asked with the other open cards, procedure step 4), checkpoint otherwise (`decisions.py provisional D<n>`).
     Answers: A, update the contract: a dated addendum in `resources/BRIEF.md` (then `resources.py refresh resources/BRIEF.md
     --reason D<n>`), the contract change and an approvals Log line, and requeued briefs for the affected items.
     B, ignore: nothing more. C, stop: `/handoff error "stopped on new input <path> (D<n>)"`.
4. Commit the manifest and any cards in the `.work` repo ("record new inputs").
A file a producer writes into `resources/` (literature notes): `resources.py record <path> --summary "<line>" --produced` when
you commit that producer's output, so it is never reported as new.

## Session end

End the session only through `/handoff`, with one outcome:
- `stage-done`: the thread's work for this session is done (its briefs `done`, approvals given). `rw` starts the next session,
  which takes the next committed thread.
- `context`: the context threshold hook fired, or the human asked `rw` to stop soon (`rw stop --soon`; the hook says so).
  Finish the current round's bookkeeping first. `rw` resumes in a fresh session, or ends the loop if a stop was asked.
A plain `rw stop` needs nothing from you: finish the thread as usual; `rw` starts no new session.
- `project-done`: no thread is `committed` any more (`agenda.py next` prints `none`).
- `error`: something only a human can fix outside the workflow (a missing tool, a broken repo). Put it in a blocking card first if you can.

Context threshold: min(300k tokens, 60% of the window). Reasons: binding files read at session start lose weight in a long
context; every turn re-reads the whole context, so cost per turn grows with it; finishing a round and the handoff need about
50k of headroom; auto-compaction stays the last resort. The PostToolUse hook checks it after every dispatch and tells you.

## Procedure

1. Check that `.work/state.md` exists. If not, stop: the project needs `/intake`. If `.work/threads.md` or `.work/ideas.md` is
   missing, the project predates the agenda: run `python3 ~/dotclaude/scripts/project_update.py` (it seeds the agenda from the
   playbook and the current stage) and show the agenda in chat (`agenda.py list`) before continuing. An open request
   (`request.py list --status open`) is finished first: it is work the human committed and is waiting on.
   Then `python3 ~/dotclaude/scripts/repos.py check`. On exit 1 (`.work/` not a repo, a missing exclude line, or a workflow file
   tracked by the project repo): `repos.py init` fixes the first two. A tracked workflow file is a blocking card (untrack it with
   `git rm --cached`, message shown first, or stop); never untrack anything without the answer.
2. Read, in order: `.work/state.md`; `.work/threads.md`; the latest file in `.work/handoffs/` (not `_template.md`; fold in any
   `*-auto-*.md` snapshot); `.work/contract.md`; `.work/approvals.md`; `resources/BRIEF.md`; the playbook file
   `~/dotclaude/skills/intake/playbooks/<playbook>.md`; open ideas and questions in `.work/ideas.md` that the thread names.
3. Load the `model-routing`, `review-gates` and `commit-style` skills. Check `resources/` against the manifest (above).
3b. Inbox from side sessions: `python3 ~/dotclaude/scripts/rwctl.py inbox list --json` (agenda changes first). Apply each,
   then `rwctl.py inbox done <name>`:
   - `agenda`: the agenda skill, steps 3 to 5, with its `text` as the human's request (`--by human`).
   - `request`: write `text` to a scratch file, `request.py record --text-file <file> --slug <slug> --title "<title>"
     [--scope "<scope>"]`, then `request.py close RQ<n> --status deferred --summary "queued in a side session"`. Step 8 runs it.
   - `idea`, `question`: `capture.py idea --text ... --kind ...`; `deadend`: `capture.py deadend --what <before |> --why <after |>`;
     `decision`: `capture.py decision --title <text> --reason "decided in a side session"`;
     `summary`: write `text` to a scratch file, `capture.py summary --session <session> --file <file>`.
   Commit the `.work` repo ("apply notes from a side session"). Mention what was applied in the handoff.
4. Pending decisions: `decisions.py list`. Ask every `open` card now (blocking first). Requeued briefs in `state.md` run first.
5. Open issues: for each artifact with reports in `.work/issues/`, run
   `python3 ~/dotclaude/scripts/review_status.py .work/issues <slug>` and keep every artifact whose status is not `converged`.
6. Pick the thread: `python3 ~/dotclaude/scripts/agenda.py next`. `none`: run `/handoff project-done`.
   Set `state.md` `- stage:` to `<T-ID> (<stage ID> <title>)`, or `<T-ID> (<title>)` for a thread without a stage.
   Thread start: note the base revision (`repos.py rev`) and `python3 ~/dotclaude/scripts/budgets.py mark --thread T<n> start`.
   A thread resumed from an earlier session keeps its briefs' `- base:`; a brief without one takes the commit of its
   first Review log row (the text before the thread's first revision), never the current revision.
   Resolve the thread's `depth` if it is `auto` (rewrite, prose, restructuring with no statement change: light; new
   definitions, statements, proofs, designs: standard; main theorem or final deliverable: thorough) and record it with
   `agenda.py --by orchestrator set T<n> depth=<depth>`. Every brief of the thread gets `- depth:` and `- base:`.
   A brief that already has review rounds and changes depth also gets `- depth from round: <next round>`, so its round
   limit counts from there.
   - Its `next` starts with `decide first:`: write that question as a blocking card in plain words (options with
     consequences, e.g. change the contract, do it within the contract, park the thread) and ask it before planning.
     Apply the answer (contract change through a dated brief addendum and an approvals Log line; or a narrower goal;
     or `agenda.py set T<n> status=parked` and pick the next thread), then clear `next`.
   - A thread with `stage: S<n>`: run that playbook stage as written (goal, agent, output, acceptance, gates), toward the
     thread's `goal` and `next` if they narrow it.
   - A thread without a stage (the human added it): plan briefs from its `goal`, `covers` and `next`, with gates chosen by the
     request skill's rules (`request.py gates`). A goal that would change scope is a blocking card first.
   - A thread whose work turns out to need a decision of direction (not a technical one): blocking card, as usual.
   Work on the project repo's current branch; record it in `state.md`. Create a branch only when the work must stay apart from
   it, named `work/<thread-id>-<slug>`, local only.
7. Work loop, for each brief of the stage:
   1. Write the brief from `.work/briefs/_template.md`, every field filled (artifact slug, stage type, critical, main theorem, gates
      from the playbook). Trace each acceptance criterion to R-IDs or C-IDs. Tier per routing.md. Budget: `budgets.py get <stage type>`.
      Log non-default tiers in `decisions.md` (`class: logged`). Commit.
   2. Dispatch the producer with the Agent tool. Prompt: the brief path, and nothing else the files do not hold.
      The PostToolUse hook logs usage to `.work/usage.tsv`; never write that file yourself.
      Commit its output: paper and code in the project repo, `.work/` files in the `.work` repo.
   3. Register proposed claims in `claims.md` as `draft`. A claim that depends on a provisional card is set by `decisions.py`, not by hand. Commit.
   4. Run the checks per the review-gates skill and the brief's depth, with the write guard around every reviewer
      dispatch: in light and standard, dispatch every check `review_status.py` lists in one message (they run in
      parallel), then one producer revision for all their findings. Record each report with `review_round.py` (one
      call: validation, Review log row, one commit, verdict).
   5. After every round, act on the last line of `review_status.py .work/issues <slug>`,
      `overall: <status> -> <action> [gate reviewer issue]`, and nothing else:
      - `none` (`converged`): close the brief. `none` (`converged-provisional`): close it, claims `provisional` (step 6).
      - `run`, `next-gate`: next round or gate. `extend-budget`: set `- extended: yes` in the brief, log it (`class: logged`), continue.
      - `arbitrate` / `arbitrate-mythos`: arbiter per review-gates.
      - `human`: a card per review-gates "Escalating", with the class from `approvals.md`. Checkpoint class: continue provisionally
        with the recommended option. Blocking: ask now.
   6. On convergence: update `claims.md` (`checked`, `verified` with `verified_by`, or for `converged-provisional` keep `provisional` and
      set `base_status` to what the gates earned), set the brief to `done`. Commit.
8. Deferred requests (`python3 ~/dotclaude/scripts/request.py list --status deferred`): run each through the request skill,
   steps 2 to 4 (no record, no wait), before the stage-end steps below. Briefs written for a request carry `- request: RQ<n>`.
9. Thread end, in this order: `lint_tex.py --build` once on the changed files (a failed build or a new, unaccepted finding
   goes back to the producer). If the stage has an approval (G5), the summarizer packet, shown in chat; then the checkpoint
   (above), which includes a checkpoint-class approval card; then a blocking approval card, if any.
   Paper changes: if the thread committed in the project repo (`repos.py pending`), show `repos.py diff <base> --stat` and,
   in plain words, what changed in each section; then a blocking card "Approve this thread's changes to the paper?"
   (approve: they become one commit; keep working: your notes become the thread's next step; set aside: they move to a
   local branch and the paper returns to the thread start). Approve: `repos.py squash --since <base> -m "<message in the
   human's style>"`, with `--into <the project branch in state.md>` when the thread worked on a `work/*` branch. Keep working: `agenda.py set T<n> next="<the notes>"`, the thread stays first. Set aside:
   `repos.py set-aside --since <base> --branch work/T<n>-set-aside`. If `squash` refuses (a commit not made by the
   workflow in between, or one already pushed), say why in one line and leave the commits as they are.
   Usage: `budgets.py mark --thread T<n> end`, then show `budgets.py usage --thread T<n>` as the last line of the thread
   summary (information only; never in a card). Then update the agenda:
   `agenda.py --by orchestrator set T<n> status=done` when its goal is met, or `next="<what remains>"` when more sessions are
   needed (it stays first). Commit. Then `/handoff stage-done`. Before any handoff, update `state.md`.

Commits: follow the `commit-style` skill, in the repo that holds the change (Two repos, above). Messages say what changed
("add proof of lemma 2" in the project repo, "review model, round 2" in the `.work` repo), never which agent, reviewer, model
or tool produced it. Project repo messages carry no workflow terms.
