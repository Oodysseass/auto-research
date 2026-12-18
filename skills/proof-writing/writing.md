# Writing the proof

Read `argument.md` first. This file is about the text of a proof whose argument is already
known.

## 1. Reader and density

The reader is experienced with proofs. The owner: "You can write in a way that mature people with
proofs could be able to follow".

**A standard step is written with its citations and is not explained.** A case dropped because
the statement is symmetric in two of its objects, a quorum intersection followed by 'signs only once', a contradiction that the cited
lemmas give directly: none of these needs a sentence about why it works.

- Rejected: "Without loss of generality i = 1 and i' = 2, since the claim is symmetric in the two
  parties."
- Accepted: "Let i != i', without loss of generality i = 1 and i' = 2, and let P be an honest
  member of S'."

**A fact the step depends on is on the page at the point of use.** This holds even if the fact
was said three sentences earlier. When a party was picked from a set that had been defined as a
set of honest parties, the owner still required the word: "but you do have to mention that V_3
is honest". His preferred form was the shortest one: "you could just say be an honest member of"
the set.

These two rules pull in different directions on purpose. Reasons the reader can supply are left
out. Facts the step uses are stated. The test is whether the reader would have to search the
text or do a computation to accept the step.

**Clear is not the same as long.** The owner's distinctions:
- "it's one thing being crystal clear and another thing being redundantly verbose."
- "I didn't ask you to make it more verbose. I asked you to speak clearly."
- "Explaining correctly and concretely is not the same as being verbose and writing so many
  things."

A request to write a proof more clearly was once answered with a proof a third longer; the added
third restated rules of the construction and wrote one argument in both cases. The opposite
failure also happened: after 'verbose', a proof was compressed until referents and reasons were
lost, and that was rejected as well. When a proof is called unclear, look for the missing
referent, the missing fact or the wrong structure. Do not add text. When it is called verbose,
remove what is said twice and what the reader can supply. Do not remove what a step uses.

## 2. The shape of the owner's own proofs

The examples in this section are rewritten over generic objects from proofs the owner wrote by
hand between 2024 and mid 2026. They show shape and density. They are not a standard of rigour:
some of those write-ups were internal and contain sketches.

**Many small lemmas with plain statements, and short proofs.** Most of his proofs are three to
eight sentences. A lemma is one sentence in words: 'No two conflicting values can be finalized.'
(In a paper the statement also carries its quantifiers and parameters, and 'except with
negligible probability' where signatures are computationally secure.)
When the property relates two parties, the statement names them: 'Consider honest parties P_1
and P_2. If P_1 finalizes v and P_2 finalizes v' in the same slot, then v = v'.'

**Quorum arguments are counts.** Sizes are given as numbers, and the arithmetic is inline:

> Let n > 3f. A value is finalized with n - f signatures, and an honest party signs at most one
> value per slot (Line n of Algorithm m). If two conflicting values are finalized, at least
> n - 2f parties signed both, and at least n - 3f > 0 of them are honest. Each of these signed
> two values in one slot, a contradiction.

No party is named, because none is referred to again.

**Protocol behaviour is cited by line.** 'From Line n of Algorithm m, a party signs a block only
if it has signed its parent.' Where no single line shows it: 'by construction'.

**A corollary or a top-level theorem is assembled in one line.** 'Follows directly from Lemma A.'
'Follows directly from Lemmas A, B and C.' The work is in the lemmas.

**A proof that repeats an earlier one says so and gives only the difference.** 'As in Lemma A,
with the view-change quorum in place of the second set of signers.'

**Timing proofs go time by time.** 'By t + d, every honest party has received m. By t + 2d, the
leader has n - f replies. So by t + 3d every honest party has voted.'

**Two times, two indices or two heights that the statement treats alike are ordered with a bare
'without loss of generality'.**
'Without loss of generality, r_1 <= r_2.' Then the two cases r_1 = r_2 and r_1 < r_2 are one
short paragraph each, opened by 'If r_1 = r_2' and 'If r_1 < r_2'.

**A contradiction proof opens by supposing the negation and, where useful, takes the minimal
witness.** 'Suppose towards a contradiction that the two ledgers conflict. Take the minimum
index i at which they differ.'

**Algebra is displayed only when it is the step that carries the proof**, as one aligned chain
introduced by 'It suffices to show that' or 'We check that'.

## 3. What a step may cite

Inside a proof, a property of the protocol is justified by one of: a line of the pseudocode, a
named function of it, 'by construction', a definition, an assumption of the model, or a lemma.
The owner: "Either you should say by construction or mention a code of line. A text is not a
fact to be cited as argument."

- Rejected: "A party votes only for a block whose parent is certified (Section 3.2)."
- Accepted: the same sentence with "(Line n of Algorithm m)", or "(condition (1) of Definition
  d)", or "by construction".

A prose section is cited only outside the argument, as a pointer to an explanation.

**Read the line before citing it.** The owner does not check code references: "you should triple
check that the code does what you argue it does." Cite the line that itself shows the claim. A
neighbouring line, or a line that shows half of the claim, is a wrong citation even when the
claim is true. The working standard for a check: a citation is exact only if the cited line
alone shows the claim.

**Cite the fact, not the proof of another result.**
- Rejected: parts (a) and (b) of a proof ending with "by the proof of (c)".
- Accepted: the shared fact stated as a claim at the start of the proof and cited as "by the
  claim".

## 4. Names and notation

**An object that a later sentence refers to gets a name where it is introduced. Nothing else is
named.** The owner on a proof that wrote 'an honest party' five times and then 'these', 'some
honest party' and 'the other': "You don't keep good accounting of the honest validators you
intro. Also, there is a lot of overloading". Naming every object is not the cure; see
`argument.md`, section 2. If many names seem necessary, the argument is probably about sets and
is being told about individuals.

**One letter per type of object, across the whole document.** Primes and indices distinguish
several objects of one type. The calligraphic letter is the set of them. The owner: "It is a good
practice to use a letter for element and mathcal of that letter for the set." The same objects
are not renamed inside one proof (v and v', and later v_1 and v_2).

**A parameter keeps its meaning.** A symbol that denotes the maximum number of faults is never
rebound to a smaller number inside an argument. An argument that uses fewer faults says so in
words or with a number.

**No terms new to the proofs unless needed.** The proof section uses the terms of the model and
the construction. A term that only the proofs need is defined where it is first used. No coined
labels for steps or cases.

## 5. Cases, induction, boundaries

- A case dropped because the statement is symmetric in two of its objects (two parties, two
  rounds) is announced with 'without loss of generality', and the symmetry is not explained
  (section 1). Any other 'without loss of generality' gets one clause that says why nothing is
  lost.
- Cases are labelled and each one ends at its conclusion.
- An induction says what it is on, in one phrase: 'on the order in which objects enter the set',
  'on the view number'.
- A proof of an invariant gives one reason per way the invariant could break. It does not walk
  through the pseudocode branch by branch. A proof that visited every branch with a line number,
  including branches of an unrelated mechanism, was rejected; the accepted version stated the
  induction and gave one reason per way of entering the set.
- Boundary cases get one line each: the initial object (it often has the property from the start
  and was produced by no rule), the first index of an induction, the first instance of a
  repeated phase, a threshold met with equality.
- Events at the same instant are ordered explicitly, with the model assumption that orders them
  (for example that delays are strictly positive).

## 6. Saying it once

- An argument or a fact that appears several times in a proof is stated once and cited.
- The proof does not restate rules of the construction (see `argument.md`, section 3).
- No sentence about the text itself beyond a one-line plan.
- A claim stays with its reason in the same sentence.
- A 'because' in explanatory prose around a proof is a claim about every execution. Twice, a
  reason added to such prose was true only in the good case, while the proofs were sound.

The owner on a proof that had grown in a rewrite: "The proof got much bigger. Is it needed?"
Ask that question of every paragraph before showing a proof.

## 7. Endings and arithmetic

**A part ends at what it set out to show**, with the objects of the statement named. A sub-proof
that derives an inequality about an auxiliary object and stops leaves the last step to the
reader. End with the statement: 'which gives both claims', 'so P' counts x'.

**Do not leave the reader to compute.**
- Rejected: "They run step k' at time t + 1, or they finish the phase at t + 1 and k' = 1."
- Accepted: "If P' finishes the phase at time t + 1, then k' = 1, and P' runs step 1 at time
  t + 2. Otherwise P' runs step k' at time t + 1."

## 8. A flagged sentence is an example

When the owner marks one sentence as verbose, unclear or wrong, the mark is an example of a
fault, not the list of its occurrences. Find every instance of the same fault in the text. His
words: "Use all instructions that I have given you, not only concrete things."

## 9. What never goes into the document

Who checked what, the names of working notes, the history of a proof, review rounds. This
information goes to the owner in conversation.
