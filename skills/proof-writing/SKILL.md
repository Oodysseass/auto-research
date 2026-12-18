---
name: proof-writing
description: How to find, state, write and check a pen-and-paper proof (lemmas, theorems, impossibility results, attacks stated as theorems) in distributed systems and cryptography. Load before stating a lemma, before writing or revising a proof, and before checking one.
---

# Proof writing

A proof here is written for a reader who is experienced with proofs. That reader wants the
argument: the objects it is about, the one or two facts that carry it, and the source of each
step. Most of the proofs that were rejected in practice were not wrong. They were long and hard to
follow, because the writer started writing before knowing the argument, and the text followed
the search for the proof and not the proof.

So the centre of this skill is the step before writing. Form comes second.

## Three questions before writing

1. **What is the statement**, in the form one would say it aloud to a colleague?
2. **What is the argument about?** Which objects (two sets, one party, an order of events), and
   which fact carries it (a quorum intersection, an invariant, a count, two executions that a
   party cannot tell apart)?
3. **Can the argument be said in three sentences?** If yes, the proof is those sentences with
   their citations, plus whatever the argument is about and must be defined in full: the
   executions of an impossibility proof with their schedules, a simulator, the variables and
   bad events of a probabilistic proof. If no, either the argument is not found yet, or the
   statement hides several statements and needs to be split.

Do not start writing until the third answer is yes for every lemma.

## How to read these files

The rules are judgments with their reasons. They are not mechanical. The owner rejected a rule of
the form "a rewrite must not be longer than what it replaces" with the words "this is not a rule
that would be applicable every time". Length, the number of named objects and the level of detail
follow from the content of the argument. When a rule here does not fit the proof at hand, follow
its reason.

Text in double quotes in `argument.md`, `writing.md` and `checking.md` is the owner's own wording
from corrections of proofs (2026-12), except after the labels 'Rejected' and 'Accepted', where
the text is an example rewritten over generic objects. Everything else in those files is a
reading of his corrections that worked in practice. Section 2 of `writing.md` describes the
proofs he wrote by hand. In `families.md`, quotes are from the cited papers.

## Which file to load

| Task | Load |
|---|---|
| Stating a lemma or theorem, decomposing a result into lemmas, planning a proof | [argument.md](argument.md) |
| Writing or revising a proof | [argument.md](argument.md), then [writing.md](writing.md) |
| Choosing the shape of a proof, or checking a proof of a known kind (counting on typical executions, quorum intersection, liveness after GST, induction, impossibility and lower bounds, reductions, simulation, game-theoretic arguments, races and settlement bounds) | [families.md](families.md) |
| Checking a proof, your own before showing it or someone else's as a reviewer; applying review findings | [checking.md](checking.md) |

## Precedence

- The project's `.work/model.md`, `.work/glossary.md` and `.work/claims.md` bind. A statement
  that is fixed there is an input. This skill never licenses changing it.
- The `academic-writing` skill governs sentence mechanics and LaTeX. Sections 5 to 7 of its
  `paper-architecture.md` hold the conventions of the published corpus for statements and
  proofs (typical executions, openings, case labels, closings). This skill governs how to arrive
  at the argument and how densely to write it. Where a corpus convention and a rule the owner
  stated disagree, the owner's rule wins.
- The `domain` skill's `proof-techniques.md` is the catalogue of techniques with their variants
  and models. `families.md` here says how to write each kind.
