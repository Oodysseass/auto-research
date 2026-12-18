# Model

Binding for every agent. Proofs and arguments may use only the assumptions listed here.
Changing it after approval needs human approval (see `approvals.md`).

- status: <draft | approved>
- approved at commit: <project>+<.work> (`repos.py rev`)

## Parties

<Who participates, how many, which are honest. Example: n validators, at most f Byzantine.>

## Timing and network

<Synchronous, partially synchronous (GST), asynchronous, or rounds. Delay bound and who knows it.>

## Adversary

Powers: <corruption model (static, adaptive, mildly adaptive), message scheduling, computational power or stake fraction.>

Limits: <what the adversary cannot do: forge signatures, exceed the corruption bound, delay beyond Delta after GST.>

## Oracle or setup

<Random oracle, PKI, common reference string, genesis, trusted setup. "None" if none.>

## Protocol

<Pointer to the protocol: file, section and algorithm labels. Do not restate it here.>

## Notation

<One paragraph: indexing conventions, prefix relation, length vs height, rounds vs slots, "by round r" convention.
Point to `glossary.md` for terms and macros.>

## Assumptions

One row per assumption. A proof step that uses something not listed here is model drift.
The columns after the label follow the `model-audit` skill, sections 1, 2, 3 and 7. No cell is left empty.

- Kind: setup, network, corruption, honest conduct, strategic conduct, or accounting.
- False if: who can make it false (nobody, environment, honest parties, adversary), and for the adversary, by which strategy and at what cost.
- Basis: standard with a citation, derived with its C-ID, or assumed with a pointer to the argument.
- Needed: the attack, impossibility result or cited theorem that shows it is needed, or `open`.

| ID | Statement | LaTeX label | Kind | False if | Basis | Needed |
|---|---|---|---|---|---|---|
| A1 | <one line> | <asm.name or none> | <kind> | <who, how, cost> | <standard [cite] / derived C-ID / assumed, see ...> | <C-ID / [cite, Thm n] / open> |

## Utility and executors

For models with rational parties, payments or penalties. Write "None" otherwise.

Utility counts: <terms>. Utility omits: <what a party gains or loses in practice that the utility leaves out>.

Excluded by definition: <strategies that a budget, cost or utility definition leaves out, and where the text says so>.

| Rule the proofs invoke | Executed by | Why that party does it |
|---|---|---|
| <penalty, payment, relay, timeout> | <party> | <honest by assumption A-ID / gains by C-ID / assumed, stated in the text> |

## Coverage

One row per class of adversary strategies (`model-audit` skill, section 8). Each row has exactly one of the last three cells filled.
Rows are added by the modeler and by the counterexample search, and are never deleted.

| Strategy | Excluded by | Bounded by | Open, stated in |
|---|---|---|---|
| <one line> | <A-ID> | <C-ID> | <label of the remark or section> |
