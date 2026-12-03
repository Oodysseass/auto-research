# Academic writing: proposals and research statements

Applies to text that presents research instead of reporting it: research proposals, problem
statements, research statements, summaries of previous work, project descriptions, cover letters.
It does not apply to papers. For a paper, `mechanics.md` and `paper-architecture.md` govern.

Source: the author's own rewrite of a proposal problem statement (2026-11-27). Two drafts were
rejected first. The author called the first one "catchy and pompous and not humanly". The
instruction for this register was: "straightforward, immediate, to the point, short, with
rhythm". The rules below are read off that rewrite. Lines marked *(interpretation)* are
inferences from the rewrite, not something the author stated.

---

## Precedence

For these documents, this file governs voice and sentence shape.
`mechanics.md` still governs the following: no em dashes, noun-phrase headings, no unsound
claims, no invented vocabulary, no metaphors, established notation.

Three rules of `mechanics.md` are relaxed here:

- "One idea per sentence". A sentence may carry a statement and its reason, or two related
  statements joined by "and", "while" or "but".
- "A paragraph starts with its shortest sentence". A paragraph starts with the sentence that
  says what the paragraph is about.
- "No hedging". Plans and open questions are stated as plans and open questions: "this proposal
  aims to", "it remains a question whether", "may". Results are still stated without hedges.

---

## Sample documents

When the author gives a sample document by someone else to base a text on, take from it the
structure and the operational details only: which sections exist and in what order, the
length, the header block, the layout, the reference format. Do not take its voice, its
rhetorical devices or its sentence patterns. The voice is the one of this file.
Author's words (2026-11-27), after a draft imitated a colleague's proposal: "You should only
follow the structure and take the operational stuff."

---

## Voice

A researcher explains to a colleague what the problem is and what they want to do about it.
Nothing is staged, and no sentence is written to be quoted.

- **Say it directly.** State the situation at the level of the field. "Protocols in theory are
  still analyzed in models that do not depict the reality of deployed systems."
- **Connected sentences.** Sentences are complete, of medium length, and linked with ordinary
  connectives: "However", "Specifically", "Furthermore", "Lastly", "while", "although".
  The connectives carry the rhythm.
- **Name the items.** Give the concrete list instead of an abstraction: "censorship, MEV,
  bandwidth limitations, spamming". *(interpretation)* This is what "painting a picture" means
  here: the reader sees the concrete phenomena, not a story.
- **Modest verbs.** "aims to", "has been explored", "may have". No claim of importance, novelty
  or urgency that the text does not back up.
- **Short.** A paragraph has three to five sentences. A section says what it has to say and
  stops.
- **Impersonal for plans.** No "I will", "I plan", "I would like", "my". The author found the
  first person "weird" in a proposal (2026-11-27) and asked instead to "state just what things
  are open to exploration and where this PhD can give insight and have results". Write "it is
  not known whether", "is open to exploration", "this PhD can contribute", "this proposal aims
  to". "We" is allowed in two places: for co-authored previous work ("we study"), and
  generically for the field ("the attacks we have been observing", "that we are aware of").

---

## Structure of a problem statement

One paragraph per step, in this order:

1. Context in one sentence, then the gap.
2. The gap in detail, one aspect at a time (for example network, parties, properties).
3. What exists already, with citations.
4. What this proposal will do, and what should come out of it.

Details of results, bounds and numbers belong to the research questions, not to the problem
statement. *(interpretation)*

## Structure of a research question

Each objective is one paragraph, impersonal, in this order:

1. The goal: "The goal of this objective is to define ..., and to understand ...".
2. What is known, with citations.
3. What is open, in one or two sentences that name the open items. Not one sentence per item.
4. Where the PhD can give insight and results: "This PhD can contribute lower bounds for these
   trade-offs, together with protocols that match them." Or what is open to exploration:
   "A definition for the Byzantine setting, [...] are open to exploration."

The author does not commit to specific future work. Never invent a commitment on the author's
behalf. A draft that promised "I will settle whether X, by a protocol or by an impossibility"
was sent back with: "You can mention some existing work but not commit to future work, i.e.
state that this is already done in some work that allows for new results" (2026-11-27).

A paragraph that only lists open questions, one "it is open whether" per sentence, with no
goal and no statement of where results can come from, is weak. The author's verdict on such a
paragraph was "really weakly stated" (2026-11-27).

## Objectives and methodology

An objective is a result the work aims at. A thing that is used throughout the objectives is
not an objective, even when it is a research interest in its own right. In the proposal this
note was written for, refined assumptions (rational validators, asymmetric trust, network
models) and formal verification were first drafted as objectives. The author moved both out:
"I meant for it to stop being an objective but a thing used throughout objectives."

Such topics go in a separate "Methodology" section after the objectives, one paragraph each.
A paragraph there has the direction form: existing work that already took this step and what
it obtained, what remains underexplored and why it matters in practice, and how it applies to
the objectives.

When unsure whether a topic is an objective or a method, ask the author before drafting.

## Structure of a previous-work section

One short opening sentence that says what the works have in common.
Then one paragraph per work: the setting, what was done, the outcome. Two or three sentences.
Co-authors are named in the sentence: "In [1], together with X and Y, we study ...".
One closing paragraph that ties the works to the proposal in plain words.
No claim about work that is unfinished or unpublished: no "work in progress", no "in
preparation", no preliminary results.

---

## What to avoid

The general diagnosis is in "Tone and flow" of `mechanics.md`: pompous, no flow, weak.
Each item below is followed by a sentence from the rejected drafts.

- **Aphorisms and punchlines.** "Practice has not waited for the theory."
  "Neither is what a deployment needs."
- **Setup and reveal.** "A protocol that confirms a transaction after an hour is live. So is a
  protocol in which a single leader chooses the transactions of every block."
- **Runs of very short sentences for effect.** "Deployed blockchains are judged on more."
- **Colon reveals.** "The price is latency: the confirmation depth grows with time."
- **Slogan openers and closers.** "My work so far changes one assumption at a time."
  "The four questions share one aim: a model whose theorems describe the protocol that runs."
- **Parallel constructions built for effect.** "It gives every party the same fault
  assumption, while ... It gives every party the same network, while ..."
- **A headline question in italics, or any rhetorical question.**
- **Staged scenarios.** "Consider what this tells a user who submits a transaction."
  *(interpretation)* The author replaced the scenario with direct statements about the field.
- **Figurative verbs.** "The price is paid in censorship."

A quick test: if a sentence would work as a slide title or a tweet, rewrite it as a plain
statement and attach it to its neighbour with a connective.

---

## Language

Keep the register and correct the language. The reference text below is the author's draft with
slips of grammar and spelling fixed. Do not imitate slips, and do not polish the text into the
compressed voice above while fixing them.

---

## Reference excerpts

Problem statement, first two paragraphs:

> Consensus protocols have been studied for decades, and have gained even more interest in
> recent years with the rise of blockchain technology. However, protocols in theory are still
> written and analyzed in outdated models, that do not depict the reality of deployed
> systems. The model may not capture the heterogeneity of the network, the adversarial model is
> sometimes simplistic, while the properties are not defined in a way that captures the real
> needs of users and applications.
>
> Specifically, the assumptions and the properties should be updated to reflect the intricacies
> of the real world; the network is a mix of synchrony and asynchrony, with periods of each,
> and links between nodes that differ in speed and reliability. Parties taking part in the
> protocol cannot be grouped just into honest and Byzantine, but may have different assumptions
> and different trust relationships. [...] Lastly, the properties of safety and liveness are
> not enough to capture the attacks we have been observing in deployed systems; censorship,
> MEV, bandwidth limitations, etc.

Observe: context then gap in the first two sentences, one aspect per sentence afterwards,
connectives at the start of sentences, a concrete list at the end, no sentence written for
effect.

The same content in the rejected voice:

> A consensus protocol is proven secure in a model. [...] Deployed blockchains are judged on
> more. A protocol that confirms a transaction after an hour is live. So is a protocol in which
> a single leader chooses the transactions of every block. Neither is what a deployment needs.

Observe: every sentence is correct, and the paragraph still reads as a performance.

Previous work, one entry:

> In [1], together with Avarikioti and Stefo, we study quorum-based protocols in which no
> validator is assumed to be honest. Every validator is either rational or Byzantine, and the
> only honest party besides the clients is a single full node, whose identity is unknown.
> Under synchrony, we build a finalization layer on top of any certifiable quorum-based
> protocol that stays safe regardless of how the validators behave, and we bound how much an
> adversary can censor using only the rewards of the protocol.

Observe: setting, then what was done, then the outcome, in three connected sentences.

---

## Checklist

- [ ] No sentence works as a slogan, a slide title or a punchline.
- [ ] No rhetorical question, no italic headline question, no staged scenario.
- [ ] Each paragraph opens with what it is about, and sentences are linked with connectives.
- [ ] Abstractions are followed by the concrete items they stand for.
- [ ] Plans read as plans, open questions as open questions, results as results.
- [ ] Each objective opens with its goal, then what is known, what is open, and where the work
      can give results. No first person and no invented commitment.
- [ ] Topics used throughout the objectives are in the methodology, not numbered as objectives.
- [ ] No mention of unfinished or unpublished work.
- [ ] Paragraphs have three to five sentences.
- [ ] No em dashes. Headings are noun phrases.
