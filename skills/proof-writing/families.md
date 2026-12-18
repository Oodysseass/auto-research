# Proof families

A proof in this area usually belongs to one of a few families. Each has a known shape: what is
fixed first, which objects are named, which fact carries the argument, how the proof ends, and
where it tends to go wrong. Identify the family before writing. A proof that nests two families
(a quorum argument inside an induction on views) is written as the outer one, with the inner
one as a single cited fact.

The catalogue of techniques, with every variant and the model it holds in, is
`proof-techniques.md` of the `domain` skill. This file is about writing and checking, and it is
not complete: a proof that fits none of the shapes below is not thereby wrong.
Quotes are verbatim from published papers. The pointer after a quote names the note in
`~/dotclaude/knowledge/notes/` and the place in the paper. The advice on shape is a reading of
how the cited proofs are built, and the failures are the ones the notes record.

## 1. Counting on typical executions

**Shape.** One theorem carries all the probability: executions are typical except with small
probability. Every later lemma is a deterministic statement about a typical execution. Section 5
of `paper-architecture.md` in the `academic-writing` skill gives the conventions.

**Name** the random variables, the window, and the bad events before bounding anything.
Typicality is a statement about every long window:
"for any set 𝑆 of at least 𝜆 consecutive rounds, the following hold." [garay-bitcoin-backbone: Def 4.4, p.22]
So a lemma may choose its window from the execution (the rounds between two blocks of a chain),
and it must then show that this window is long enough for typicality to apply.

The combinatorial step is written as an explicit map, not as a count:
"We show this by pairing each uniquely successful round in 𝑆 with a distinct adversarial block computed in 𝑆 ′." [garay-bitcoin-backbone: Lemma 4.9 proof, p.24]

**Close** on the inequality that typicality forbids.

**Where it goes wrong.**
- The window is not shown to have the length that typicality needs.
- Independence. Under delay, whether an event is useful depends on later events, so indicator
  variables of neighbouring rounds are dependent. The backbone sketch for bounded delay uses a
  bounded-differences bound for this reason:
  "𝑌 ′ (𝑆), as a function of the honest queries in 𝑆, is 2-Lipschitz" [garay-bitcoin-backbone: Thm 7.3 proof, p.42].
  Say which variables are independent before invoking a Chernoff bound.
- Properties treated as events. A property quantified over all rounds or all transactions is
  not automatically an event of the probability space. One paper avoids the phrase 'with
  probability' for consistency for this reason:
  "are not events in the probability space defined here." [li-close-tradeoff: Footnote 3, p.4]
- Union bounds over choices that the adversary influences (grinding on a hash or a nonce,
  resets). Each choice multiplies the failure probability:
  "when the window is too long, such a union bound would cease to work since the security loss can be exponential in the number of hashes the bad event depends on." [daian-snow-white: App E]
- Boundary effects when a map on strings is applied to a finite window. In the Praos reduction
  the mapped symbols have the intended law, but cutting at a finite prefix alters the last
  symbols:
  "In fact, the resulting 'stopping criteria' on the random variables z1 , z2 , . . . can both introduce correlations and distort the coordinatewise distribution." [david-ouroboros-praos: proof of Lemma 3]
- Asymptotic statements read as concrete ones. Give the exponent where it is available, and do
  not present a bound with unknown constants as a security level.

## 2. Quorum intersection

**The fact.** Two sets of sizes q_1 and q_2 drawn from the same n parties share at least
q_1 + q_2 - n parties. For n >= 3f + 1:
"two sets of 𝑛 − 𝑓 vote messages must intersect at ≥ 2(𝑛 − 𝑓 ) − 𝑛 ≥ 𝑓 + 1 parties" [abraham-good-case-latency: Proof of Thm 5, p7].
Every count in such a proof is stated with the resilience it holds under.

**Shape.** Name the two sets. Give the size of each with its source (a line of the pseudocode, a
definition of a certificate). Give the size of the intersection. Conclude that it contains an
honest party. Apply the one property of an honest party that gives the contradiction, with its
citation. In a single view or slot the argument is about the two sets, and a single party is
named only if a later sentence refers to it.

A model, from the pod paper: "Observe from the cardinality of $\allreps_1$ and
$\allreps_2$ that at least $\beta + 1$ replicas must be in both sets, hence at least one honest
replica must be in both sets (except if the adversary forges a signature under the public key of
an honest replica, which happens with negligible probability)."
[own-pod: App B, Lemma past-perfection safety]

**Across views.** The outer argument is an induction on views, or takes the lowest view with a
conflicting certificate. The invariant to carry is that the lock persists, as in the first such
proof: "at all times after phase k, at least t + 1 processors have v locked." [dwork-consensus-presence: Sec 3.2.1, Theorem 3.1 proof, p. 297]
The step traces one honest party that is in both the commit quorum and the later quorum, and
shows that its voting rule rejects the conflicting proposal. Here a party is named, because its
state is followed over time. The step depends on the order of that party's two actions, so it
needs views or votes to be monotone; without monotone voting a replica can vote on both
branches, "causing the commit of both w and b." [yin-hotstuff-bft: App B.1, p. 23]
Any rule that lets a party release a lock is a second route and gets its own case.

**Accountability.** The same intersection is used with a different conclusion and with no bound
on the number of faults: every member of the intersection signed two conflicting messages. The
verdict must hold "without the verdict being conditional on any presumption." [neu-availability-accountability: Sec 2]
Such a proof has obligations that a safety proof does not: that no honest party is ever
accused, as a separate step; the case of two certificates in one view and the case across
views, separately; whose transcripts hold the evidence; and that a signature identifies its
signer. Do not assume at most f faults in a proof whose point is what happens above f.

**Where it goes wrong.**
- The property of the honest member is assumed and not proved. 'Signs at most once per kind' can
  itself need a lemma, and then it must come before its first use.
- The sizes. A lemma about sets of exactly k members is applied to sets of at least k. A
  threshold that the model defines over all parties is counted over one party's local view.
- The universe. Both sets must be drawn from the same set of parties, with the same weights:
  the same epoch, the same validator set, awake parties or all parties. Restarting a
  permissioned protocol with new participants without care
  "fails to preserve even the most basic properties." [komatovic-permissioned-to-pos: Sec 1.4, p. 5]
  Count distinct signers, and count weight where the protocol is weighted.
- The time. The common member must be honest at both signing times. Under adaptive corruption
  or with old keys, 'honest' is a statement about a time.
- The route. A uniqueness argument forgets a second way in which a party leaves a state.
- Who is in the intersection. The step gives an honest party only if at most f parties deviate.
  With rational parties in the model, the common member may be rational, and a utility argument
  must replace the honesty step.
- Forgery. If signatures are computationally secure, the statement holds except with negligible
  probability, and the proof says where that enters.
- A certificate may not be enough for a party that did not watch the execution. Say for whom
  the certificate is evidence.

## 3. Liveness after GST

**Shape.** Fix a view with an honest leader that starts late enough after GST. Show that all
honest parties are in that view for long enough: this is view synchronisation, and it is its own
obligation, not a consequence of the leader being honest. Show that the leader's proposal is
acceptable to every honest party, including those that hold a lock. This is where the leader
must learn the highest lock, by a count of the form
"at least f + 1 correct replicas voted for some prepareQC matching locked QC" [yin-hotstuff-bft: Sec 4.4, Lemma 3, p. 8].
Then count the delays time by time until the decision.

**Where it goes wrong.**
- A lock that an honest leader cannot override. The paper that fixes this shows the failure:
  "We now briefly demonstrate an infinite non-deciding scenario for a 'two-phase' HotStuff." [yin-hotstuff-bft: Sec 4.4, p. 9]
- The number of consecutive honest leaders that the protocol needs is assumed to be one.
- Messages sent before GST. The model says whether they are delivered by GST plus the delay
  bound or may be lost. A delivery bound that is a maximum of two times is part of the model,
  and the proof keeps it.
- View synchronisation assumed and not proved.

The `domain` skill's `bft-protocol-design.md` and `network-and-timing.md` list the variants.

## 4. Induction and first violation

**Shape.** Say what the induction is on, in one phrase, and give the base case its own line. Two
models: "By induction on the round, apart from the write messages, every party receives the same
messages up to round $\round + 1$ in all executions." [own-pod: App E, Lemma replicas], and, for
a proof over epochs, "The security proof can be seen as an induction in the number of epochs L/R
with the base case supplied by the proof of the static stake protocol."
[kiayias-ouroboros-provably: Sec 3, Stage 2]

For a first-violation argument, state the order (by round, by view, by the order of events) and
how ties are broken, then take the first violation in that order.

For an invariant of a data structure, the induction is on the order of the events that change
it, and the step gives one reason per way the invariant could break: an object enters, leaves or
changes. It does not follow the pseudocode branch by branch.

**Where it goes wrong.**
- The base case. The initial object (genesis, the empty certificate, the first view) often has
  the property without having been produced by any rule, so 'every such object was produced by
  rule R' is false for it. The first instance of a repeated phase often differs from the later
  ones.
- Same-instant events. 'Earlier' must be defined when two events can share a time, by an order
  of events or by an assumption such as strictly positive delays. Under a rushing adversary the
  order within a round is the adversary's choice.
- The hypothesis used in the step is stronger than the statement being proved. Strengthen the
  statement or add a lemma.

## 5. Impossibility and lower bounds

**The fact, for scenario arguments.** A party's output depends only on what it sees: two
executions are indistinguishable to an honest party when its local history
"is identical in both executions" [abraham-good-case-latency: Sec 2, p3]. If a party must output
differently in two executions it cannot tell apart, the protocol fails in one of them.

**Shape of a scenario argument** (partition, split-brain, late-waking client).
1. State the theorem with its quantifiers: for every protocol in a named class and every choice
   of the parameters in a named range, there is an execution in the model in which a named
   property fails.
2. Partition the parties into named groups and give each group's size.
3. Define each execution completely: which group is faulty, what the faulty parties do, and
   the delivery schedule with explicit times. A table of executions against groups helps.
4. Name the property and the deadline that force an output in the base executions. In partial
   synchrony this needs a finite decision time, and delays chosen after it.
5. Prove a view lemma: a named party sees the same thing in two named executions. Sometimes
   this is one sentence by construction, sometimes an induction on rounds.
6. Conclude that the outputs agree, and name the property and the execution it violates.

The lower bound of the pod paper follows this shape with five groups and five executions
[own-pod: App E].

Not every lower bound is a scenario argument. Bounds on the number of messages count what an
isolated party can receive, sometimes with a randomised adversary. Bounds on rounds use chains
of executions or valency. For those, state the counted quantity or the valency notion first;
the six steps above do not apply.

**Where it goes wrong.**
- An execution is not allowed by the model. For each one, check the number of faulty parties,
  the delays and the timing assumptions. Check also that the faulty behaviour is feasible under
  the setup and the corruption model: whether the faulty parties can produce the signatures or
  the resources that simulating other parties needs, and whether the argument needs adaptive
  corruption. A late honest sender does not count against the fault bound.
- An unstated schedule. If the key step needs a message to arrive at a specific time, that time
  is written in the definition of the execution.
- The class of protocols. A hypothesis that makes the proof easier can exclude the protocol the
  result is meant for (`argument.md`, section 1).
- Who must stay silent: "Note that the success of the split-brain attack crucially requires the
  clients to remain isolated, i.e., to be silent." [sridhar-consensus-under: Sec 3.1, p.8]
- Randomised protocols. The argument needs its probabilistic version, with an explicit bound on
  the error probability for which it holds.
- True as intended, false as quantified. Statements about constructed executions often miss a
  hypothesis: a parameter is finite, a count is positive, a later message has not been sent.
- Direction. An impossibility result is stronger when its adversary is weaker. Do not give the
  adversary powers the argument does not use.

## 6. Reductions

**Between models.** The proof replaces the execution by a simpler one that is at least as good
for the adversary: "we consider a sequence of simplified processes which are 'dominated' by the
original one but are simpler to analyze." [pass-analysis-blockchain: Sec 1.6]. State the
direction of the reduction, and say which events transfer. Only events that are preserved when
the adversary is given more power transfer. A proof that hands late, sleeping or unsynchronised
parties to the adversary must count them inside the fault budget.

**To a cryptographic assumption.** Name the bad event (a forgery, a collision) and bound it
once. If the paper has a typicality theorem, put the bad event there, so that later lemmas stay
deterministic. Otherwise carry 'except with negligible probability' in the statements that
depend on it. With ideal primitives, prove the properties in the hybrid world and state the
replacement once: "any property of the protocol that we prove true in the hybrid experiment
(such as achieving common prefix, chain growth and chain quality) will remain true (with
overwhelming probability)" [david-ouroboros-praos: Sec 4].

**Where it goes wrong.**
- A reduction that held for one adversary stops holding when the adversary gains a power: "the
  static adversary given in [14] no longer dominates any possible adaptive combination of
  corruption and stalling." [badertscher-ouroboros-genesis: Sec 4.2]
- Couplings that look obvious. With fixed randomness there are cases where "'by luck' delaying
  messages improves things for the honest parties" [pass-analysis-blockchain: Sec 1.6].
- The loss is not counted. Adaptive choices and resets multiply the failure probability
  [pass-sleepy-model: Sec 1.3] [david-ouroboros-praos: Sec 4.9, Corollary 2]. Say who simulates
  the execution in the reduction and what the simulation costs.
- A strengthened adversary gives only an upper bound on the failure probability. A matching
  attack bound needs an attack that the real adversary can carry out.

## 7. Simulation and emulation

**Shape.** Define the simulator completely. Then name the events in which the simulation fails
and bound them with the property lemmas: "The only events that prevent a successful simulation
are therefore when the ledger functionality does not allow the simulator to specify the state
and the view appropriately." [badertscher-ouroboros-genesis: proof of Theorem 3]. Say whether
the two views are equal or equal in distribution, and prove that by induction on rounds.

**Where it goes wrong.**
- Composition claimed from property-based proofs: "In other words, such property based security
  definitions do not support composition." [badertscher-bitcoin-as: Sec 1.3]
- Restricted environments: "restricting the environment is not compliant with a general
  composition theorem." [badertscher-bitcoin-as: Sec 3.6]
- A functionality that is too strong. If it gives the adversary no power, the realisation
  theorem is false. An earlier ledger functionality
  "cannot be realized under standard assumptions about the Bitcoin network." [badertscher-bitcoin-as: Sec 1.1]
- A functionality that is too weak. Realising it then says little. Check what the functionality
  guarantees to an honest party before claiming the property the paper is about.

## 8. Game-theoretic arguments

**Shape.** Fix the game before the proof: the players, their strategies, the utilities, and the
solution concept by name. Solution concepts are not interchangeable, and the theorem names the
one it proves. The proof fixes a deviation and accounts for the utility term by term.

**Where it goes wrong.**
- An equilibrium shown with honest players present, in a model that has none. In such a model
  "those proofs are not sound" [mcmenamin-achieving-state: Sec 2].
- Ties. Equal utility does not make a rational player choose the protocol's action. Of a proof
  that relied on it, the same paper says: "This is logically insufficient." [mcmenamin-achieving-state: Sec 2]
  Say whether the preference is strict or weak, and what a player does when indifferent.
- Existence or uniqueness of the equilibrium is assumed. A paper that does so says of its own
  assumption: "This assumption is strong," [avarikioti-composable-game: Remark 3.9, p. 8]
- A fixed penalty against a gain that grows with the number of victims.
- An incentive-compatible protocol is not thereby a good protocol. Do not let the theorem
  suggest more than it states.

## 9. Races and settlement bounds

**Shape.** The question is reduced to a race between two processes: "A key proof technique in
this paper is to reduce the blockchain" [li-close-tradeoff: Sec 3.3, p.5] question to a race
between adversarial mining and a counting process of honest blocks. State the target (one
transaction or one time), the confirmation rule (by depth or by time) and the delay model
before the bound.

**Where it goes wrong.**
- A distributional fact applied to an interval that the execution chose. The target interval
  "is exogenous, i.e., the adversary is not allowed to adapt s to their advantage." [li-close-tradeoff: Sec 3, p.3]
  The same paper names the error:
  "mistake in the literature is to define a time interval according to some miners’ views, actions or other observed outcomes." [li-close-tradeoff: Sec 5.1, p.7]
  This is about applying a Poisson or concentration fact directly to such an interval. It does
  not forbid the windows of section 1, which typicality covers for all windows at once.
- A bound for one target transaction read as a bound for the whole ledger.
- Private mining assumed to be the worst attack outside the settings where that is proved.
- A stationary starting state assumed and presented as a worst case.
- An upper bound on the failure probability presented without an attack bound to compare it
  with, where the paper claims tightness.
