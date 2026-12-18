# Before writing: statement, argument, lemmas

Read this before stating a lemma and before writing a proof. Its steps come in order: settle the
statement, find the argument, find the lemmas the argument needs, write a short plan. Only then
write.

## 1. The statement

**Say the property in its plain form.** A statement reads the way one would say it aloud. The
mechanics of the protocol (which step, which part of a handler, which counter) belong in the
proof. If the plain form needs a term, define the term once, before the lemma.

- Rejected: "Every honest party has x after the count of every step that they run at a time after
  min(t, c + K - 1)." The owner's reaction: "Really badly stated. I understand the intuition, but
  this is bad. Again, making it more verbose would not make it more clear."
- Accepted: define 'a party has x at time t' once. Then: "If an honest party has x at time t, and
  no honest party has x before t, then every other honest party has x by time t + 1."

**Put the hypothesis that makes the claim tight into the statement.** In the pair above, 'no
honest party has x before t' replaced a `min` in the conclusion. A conclusion with a `min`, a
`max` or an 'or' clause that exists only to cover a corner is a sign of a missing hypothesis.
A `max` or `min` that is part of the model's guarantee stays: a delivery bound of the form
'by the later of GST and the sending time, plus the delay bound' is the statement, and replacing
it by a hypothesis would drop the messages sent before GST.

**Name the objects the statement is about.** If the property relates two parties, both appear in
the statement. A restatement that drops one of them has changed the claim.

**One claim per item.** If one item of a statement follows at once from another, it is a
corollary, and the statement should not list it as a separate item.

**List only what a later proof cites.** A property that is used inside one proof stays inside that
proof. A statement that lists everything true about an object is harder to read and harder to
cite.

**State the general result and give the concrete values as its instance.** Write the parameter
ranges explicitly. Do not prove a theorem for one special case and add a remark that it
generalises. The owner's wording for the target: "no overengineering, no overly specific not
applicable results, well generalized".

**A theorem must cover the object it is about.** A simplifying hypothesis that the real protocol
does not satisfy makes the theorem a statement about a different protocol. This holds most of all
for impossibility results: check that the class of protocols in the statement contains the
protocol the paper cares about.

**Settle the statement, then leave it.** A statement that changes with every message costs the
reader more than a slightly imperfect one. Decide the form before writing the proof. When the
owner gives a form, take it. A statement that is fixed in the project is never changed by the
person proving it: if it turns out false or unprovable, stop and report the smallest failing
case.

## 2. The argument

**Find what the argument is about.** Most arguments in this area are about a few objects: two
sets and their intersection, one invariant and the ways to break it, an order of events, two
executions that one party cannot tell apart. Identify them before introducing any notation.
`families.md` lists the usual shapes.

**Argue about sets when the argument is about sets.** The most common bloat came from following
individual parties through an argument that needs only two sets.

- Rejected: name two parties P_1 and P_2, their indices i_1 and i_2, their values v_1 and v_2,
  two sets S_1 and S_2 of signers, a third party P_3 in S_2, a case split, and a contradiction
  over four sentences.
- Accepted: "We use one fact. If honest parties hold signatures of one kind from a quorum for a
  value v, and from a quorum for a value v', then v = v': the two quorums share an honest party
  (quorum lemma), who signs only once per kind (uniqueness corollary)." Each case is then
  one or two sentences that apply the fact.

In that revision the complaint was about bookkeeping of names. Adding names would have treated
the symptom. Restructuring the argument around the right objects removed the names.

**Say it in three sentences.** If the argument can be said aloud in three sentences, the proof is
those sentences with citations. Objects that the argument is about and that the reader cannot
supply are still defined in full: each execution of an impossibility proof with its delivery
schedule, a simulator, the random variables and bad events of a probabilistic proof. The three
sentences are the argument, not a limit on the definitions it needs. The owner on a set of proofs that were correct and long: "I
believe all of these arguments can be made simpler and faster. They are really simple
arguments." If the argument cannot be said shortly, do not write yet.

**For each step, ask what single thing it needs.** Justify that and nothing else. A step that
carries two justifications is usually two steps or one unneeded remark.

## 3. The lemmas

**Find the invariants first.** The owner's instruction for a long proof section: "go back and
model better the invariants that suffice and are needed to prove liveness and rebuild the whole
argument", and his test: "Do you think you have proved a minimal set of lemmas with each using a
minimal set of arguments?" In that case, rebuilding the section on three invariants, each proved
once, removed several lemmas and about a quarter of the text. The lemmas are the invariants and
their consequences. A lemma that exists because the first draft happened to need it is a
candidate for removal.

**A fact that two proofs need is stated once.**
- A step of one proof that another proof needs becomes a claim or a lemma. Never cite "the proof
  of" another result.
- A fact that lemma B uses and that exists only inside the proof of lemma A goes into the
  statement of A.
- Inside one proof with several parts, a shared fact is stated as a claim at the start, with its
  cited justification, and cited as "by the claim". Such a claim is used only inside that
  proof. If another proof needs it, it is a lemma.

**A rule of the construction is not a lemma and is not restated.** A rule or a term is defined
once, where the construction introduces it. The proof section does not open with a list of
'facts' that restate rules so that proofs can cite something nearby. On such a list the owner
said: "I think these are already defined multiple times." A property that is derived, and is not
itself a rule, is a lemma with a proof.

**A detail that several proofs need is said once, next to what it concerns.** For example, the
order in which a handler runs its parts belongs next to the pseudocode or the definition, not in
each proof that depends on it.

**Order.** A lemma appears before its first use. A property is never used before it is
established: if a 'fact' that looks immediate from the construction needs a later lemma, it is a
corollary of that lemma and moves after it.

## 4. The plan

- One plain sentence before each lemma that says what the lemma says.
- A proof with several parts gets a one-line plan, and labelled parts. Each part says what it
  shows before showing it.
- When several long proofs are to be rewritten in a new style, rewrite one, get a verdict on it,
  and only then do the rest.

## 5. When the argument does not come

- Suspect the statement. Look for the smallest execution in which it fails: the initial object,
  the first round, a threshold met with equality, a single party.
- Suspect the decomposition. A missing invariant shows as the same sub-argument appearing in
  several proofs.
- Reasoning that has not been checked is labelled as unchecked wherever it is reported: a cost
  estimate, a conjecture, a claimed number of faults needed for an attack. Several such results
  were reported as findings and were wrong.
- What is argued and not proven is marked in place as a proof sketch or as not derived.
- Sampling or testing (a simulation, a run of code) can refute a statement or test a bound. It
  never establishes a statement. A computation establishes a bound only when a theorem says
  that what it computes is a bound, as in the numerical settlement analyses.
