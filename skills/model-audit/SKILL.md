---
name: model-audit
description: How to check that a model, its assumptions and the statements built on them form a closed system (each assumption typed, justified and outside the adversary's control; each hypothesis quoted wherever its result is stated; each adversary strategy excluded, bounded or declared open). Load before writing or changing a model, before fixing theorem statements, before reviewing either, and before writing an abstract or a contribution list.
---

# Model audit

A proof can be correct and the paper still wrong about what it shows. The proof check asks
whether each step follows from the listed assumptions. This audit asks the two questions around
that one: are the assumptions things one may assume, and does every sentence that reports a
result carry what the result needs. Outside reviewers ask these questions first. They are cheap
to answer before submission and expensive after.

No audit proves that a model has no hole. What this one gives is a table with a row for every
assumption and every adversary strategy and no empty cell, so that a hole is either closed or
written down as open. A cell that cannot be filled is a finding, not something to leave blank.

The checks are stated as questions with their reasons, because the right answer depends on the
model. The examples use generic objects.

## 1. What kind of assumption is it?

Every assumption in `model.md` has one kind.

| Kind | What it fixes | A reader accepts it |
|---|---|---|
| setup | keys, genesis, oracles, primitives | by citation |
| network | delays, delivery, clocks | by citation |
| corruption | who is faulty, how many, when | by citation |
| honest conduct | what correct parties do beyond the protocol: stay online, wake within a bound, reach a peer | with a reason |
| strategic conduct | how rational or profit-driven parties choose | only with an argument |
| accounting | what a definition counts: a budget, a cost, a utility term, a reward | only if its exclusions are stated |

The last three kinds are where objections land, and sections 2 to 4 are about them.

## 2. Who can make it false?

Read each assumption as a predicate over executions and ask whose actions decide it: nobody (it
is a definition), the environment, the honest parties, or the adversary within its stated powers
and budget.

An assumption that the adversary can make false is not an assumption. It is a claim, and it
needs one of three treatments:

1. prove that no strategy within the adversary's powers makes it false;
2. bound what such a strategy costs, and put the bound in the statements that use the
   assumption;
3. keep it as a condition, and say in the text what the adversary must do to break it.

An assumption that names only honest parties can still depend on the adversary. Example: "a
client is offline for at most T rounds" is about the client. If the client's remedy on waking
needs a block newer than T rounds, the assumption also says that blocks keep being produced, and
an adversary that can delay blocks for T rounds makes it false without touching the client.

## 3. Is strategic conduct derived or argued?

An assumption about how rational parties choose has one of two bases.

- **Derived**: it is an equilibrium of a stated game under a named solution concept, with a
  proof and a claim ID.
- **Assumed**: then the model states, next to it, (a) which standard solution concepts do not
  imply it, (b) the deviation it excludes, as a named strategy with what it costs and what it
  yields, (c) the argument for it, and (d) what the results become without it, if known.

Ask of each one:

- Would one party follow it if all the others do? If not, it is not a Nash equilibrium, and the
  text must not suggest one.
- Would a coalition follow it? If the model lets parties collude, the outcome their coalition
  prefers is a legitimate basis, and the argument is that every member gains.
- Does it survive one bribed party? Two bribed parties? A bribe is cheapest where one party's
  refusal changes what the others can achieve.
- What can a payment bind a party to: one action, or its conduct for good? Results often differ
  between the two, and the model has to pick one.
- Does it need a party to know something the model never gives it?

Never call an assumption a solution concept, an equilibrium or incentive compatibility unless it
is defined and proved as one.

## 4. What does each definition leave out?

A definition of a budget, a cost or a utility decides which strategies exist in the model. For
each such definition, list the strategies it leaves out and the place where the text says so.
Typical ones: saving income across periods and spending it at once; paying after the action
instead of before; an asset whose value changes after the attack succeeds; income the party
would have earned later. A reader who finds the excluded strategy first reads it as an attack.

Two lists belong in the model of any incentive result:

- **Utility**: what it counts and what it omits.
- **Executors**: for each rule the proofs invoke (a penalty, a payment, a relay, a timeout), the
  party that carries it out and why that party does so in this model. "The protocol" is not a
  party. When no party is assumed honest, a rule needs an executor with a reason to act, or the
  text says that the rule is assumed.

## 5. Does each hypothesis travel with its result?

An assumption of kind honest conduct, strategic conduct or accounting, and any assumption whose
basis is "assumed", is a **named** assumption. A result that uses a named assumption is quoted
with it wherever the result is stated: the theorem, the abstract, the introduction, the
contribution list, the comparison with prior work, the conclusion. A short phrase is enough
("against parties that coordinate", "for clients offline at most T rounds", "paying only with
the income of one period").

The test: a reader who has read only the abstract must not be able to state the result more
strongly than the theorem does.

The abstract also states the limits a reader would otherwise be surprised by: what is lost for
good, what a patient adversary can do, which property is not claimed in full.

## 6. Does a conceded limit break another result?

Every limit the paper concedes ("we do not bound this delay", "this can be withheld at no cost")
is a power the adversary has. Check each limit against the hypotheses of every other result. An
unbounded delay conceded in one remark may be exactly what makes a hypothesis of another theorem
false. Record the pairs checked. Where a limit does reach a hypothesis, section 2 applies.

## 7. Is each assumption needed?

For each assumption, record what shows that it is needed: an attack or an impossibility result
in the paper, a cited theorem with its number, or "open". For each bound, record whether it is
tight (by which attack) or where the text states its looseness. "Open" is an acceptable entry.
An assumption that no result uses is removed.

## 8. Is every adversary strategy accounted for?

The model keeps a coverage table. Each row is a class of adversary strategies. Each row has
exactly one of: excluded by an assumption, bounded by a claim, or open with the place where the
text says so. A row with none of the three is a hole.

Start the rows from:

- violating each property directly;
- every deviation the corruption model allows: equivocate, stay silent, withhold, delay, stall;
- every use of money, where there is any: pay one party, pay many, pay later, save and pay;
- time: act on an old state, outwait a timeout or a lock-up period;
- the network: isolate a party, answer in place of an honest peer;
- one row per assumption that section 2 found to be under the adversary's control.

The counterexample search adds rows. Rows are never deleted: a strategy that was considered and
excluded stays in the table with its reason.

## For reviewers

- An empty cell in the assumption table or the coverage table, for an assumption or strategy
  that the artifact uses or touches, is `major`.
- A hypothesis that the adversary can make false within its powers, with none of the three
  treatments of section 2, is `blocking`. Give the strategy as numbered steps.
- Strategic conduct stated as an equilibrium without a proof is `blocking`. Strategic conduct
  with basis "assumed" and no argument or no named deviation is `major`.
- A result stated outside its theorem without a named assumption it uses is `major`; in an
  abstract or a contribution list it is `blocking`.
- A conceded limit that falsifies a hypothesis of another claim is `blocking`.
- A strategy that a definition leaves out without the text saying so is `major`.
