# Checking a proof

For the writer before showing a proof, for a reviewer checking one, and for the writer again
when applying review findings.

## 1. Before showing a proof

1. **Derive each step by hand** from its cited source. Check that the hypotheses of every cited
   lemma hold at the point of use, including its quantities: a lemma stated for sets of exactly
   k members does not apply to a set of at least k members.
2. **Open every cited line of pseudocode and read it.** The citation is exact only if that line
   alone shows the claim.
3. **Read the statement as quantified, not as intended.** A statement can be true in the
   execution the writer has in mind and false as written. Look for missing hypotheses: a
   parameter that must be finite or positive, a message that must not have been sent yet, a set
   that must be non-empty.
4. **Check the boundaries**: the initial object, the first index, the first instance of a
   repeated phase, equality at a threshold, a single party, events at the same instant.
5. **Check that the proof proves the statement as written**, and that each part ends at its
   claim.
6. **Check the model against the usage.** A set or threshold that the model defines over all
   parties must not be counted over one party's local list in a proof. A property the proof
   relies on (a party belongs to its own list, delays are positive) must be in the model.
7. **Check every execution that the proof constructs.** Each one must be allowed by the model:
   number of faults, delays, the delivery schedule with explicit times. A schedule that the key
   step needs must be written down.
8. **Read the proof once for length.** For each paragraph: is it needed, and is it said
   elsewhere already?
9. **Build the document.** No undefined references.
10. **Keep a copy** of the text before a rewrite.

Then say plainly which text has had no independent reader.

## 2. Errors seen in practice

Each of these occurred in proofs that had already been read by their writer. The last column
says what caught it.

| Error | Typical form | Caught by |
|---|---|---|
| A property used before it is established | A 'fact' asserted as immediate from the construction needs a later lemma | Independent proof check; review by a second model |
| A fact used across proofs without a statement | Lemma B uses something that exists only inside the proof of lemma A | Independent proof check |
| A case not closed | A uniqueness argument ignores a second route by which a party leaves a state | Fresh proof check of the final text |
| A lemma applied outside its statement | Stated for exactly k, applied to at least k; a bound used later that the statement never gave | Independent proof check |
| Boundary cases | The initial object; the first index; the first instance of a repeated phase | Reviewers, each time |
| Model wording against proof usage | A threshold defined over all parties and counted over a local list; a needed membership never stated | Review by a second model |
| True as intended, false as quantified | Missing hypotheses in several statements of one appendix; no execution was wrong | First independent reading |
| An unstated delivery schedule | The key step of a constructed execution is off by one time unit without it | Independent proof check |
| A theorem about the wrong class | A hypothesis excludes the real protocol | The owner |
| Reasons in prose that hold only in the good case | A 'because' in the construction text | Review by a second model |
| Unchecked reasoning reported as a result | A cost estimate, a conjecture, a number of faults | A dispatched check |
| Imprecise line citations | A neighbouring line, or a line showing half of the claim | A reader told that a citation is exact only if the line alone shows the claim |
| A hypothesis the adversary can break | An assumption about honest parties that also needs the chain to progress; the adversary delays progress | Outside reviewers |
| Conduct of rational parties assumed, not derived | A comparison that each party is said to make, which no equilibrium implies | Outside reviewers |
| A result quoted without its hypothesis | The abstract states a bound that the theorem proves under a named assumption | Outside reviewers |
| A definition that hides a strategy | A per-period budget that leaves out saving across periods | Outside reviewers |
| Same-instant events | A step needs 'earlier in the order of events' and is sound only because delays are positive | The owner asking what a zero delay would break |

The four errors caught by outside reviewers are not errors of a proof, and no proof check finds
them. The `model-audit` skill is the check for them.

Two observations. Most of these were found by a reader with no context, not by the writer's
re-reading. And two different independent readers found the same ordering gap, which is evidence
that an independent check is worth its cost.

## 3. Independent checks

- The checker has no context from the writing: it sees the text, the model and the pseudocode,
  and is told to be critical, not to confirm.
- Technical content goes to the strongest tier available for the task. Main results also get a
  reading by a second model.
- In a workflow project the review gates do this; this file adds what to look for.

## 4. Applying a finding

Review findings were the main cause of proofs growing. Two rounds in which every finding was
answered with an added clause or paragraph inflated a proof section until it needed a separate
pass to cut it back.

For each finding, in this order:
1. Is the sentence that the finding is about needed at all? If not, delete it.
2. If it is needed and wrong, fix the claim.
3. If it is needed and unjustified, add the citation or the missing qualifier. Not a paragraph.
4. If the finding shows that a fact is missing from a statement, change the statement (where it
   is not fixed) or report it (where it is).

A finding that says a proof is unclear is answered by finding the missing referent, fact or
structure. A finding that would be satisfied only by more explanation of a standard step is
answered by the citation.

## 5. For reviewers

- Report a gap. Do not fill it and pass the proof.
- A finding names the step, what the step needs and does not have, and the smallest case in
  which it fails if there is one.
- Do not ask for more explanation of a standard step that carries its citations. Do ask for a
  fact that a step uses and the text does not state at that point.
- Length is a finding too: a rule of the construction restated in the proofs, an argument
  written twice, a proof that walks the pseudocode where one reason per case would do.
- Use `families.md` for the known failures of the kind of proof at hand.
