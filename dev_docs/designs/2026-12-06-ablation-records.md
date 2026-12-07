---
created: 2026-12-06
status: proposed
tracks: https://github.com/bestdan/agent-guidance/issues/142
---

# Ablation records as evidence for prose guidance changes

Agent-facing prose costs context in every session that loads it, and nothing
today shows whether a given rule changes what an agent does. This design makes
a PR that adds, removes or changes a rule carry an **ablation record**: a dated
research record that runs probe tasks with the rule present, absent and (when
needed) inverted, grades each run with a deterministic check, and gives a
verdict of keep, delete, convert to a check, or keep for a stated reason. A
record is valid only if it shows that the probe reached the point where the rule
decides the outcome, and either that the grader can fail or what other than the
prose decides it. Without that, a "no difference" result says nothing. The harness that produces records is a
generalized `ablate.py` shipped by this plugin. A repo's gate checks that a
record or an exemption is declared, and never runs one.

## What is true today

The technique has been tried once, in
[`bestdan/workflow-skills`](https://github.com/bestdan/workflow-skills).

- [`evals/ablation/ablate.py`](https://github.com/bestdan/workflow-skills/blob/main/evals/ablation/ablate.py)
  (from [workflow-skills#1721](https://github.com/bestdan/workflow-skills/pull/1721)) clones that repo per run, writes one of three
  `AGENTS.md` variants into the clone (`full` at a fixed ref, `trimmed` at
  `HEAD`, `none` as a one-line file), runs `claude -p` with
  `--setting-sources project` so user settings and plugins stay out, and grades
  the clone or the final answer with one of seven grader kinds. Everything
  specific to that repo is hardcoded: the variant file, the three conditions,
  the allowed-tools list, a Copilot-regeneration step in `prepare`, and graders
  that call its `scripts/validate.py`.
- [The 2026-12-05 prose audit](https://github.com/bestdan/workflow-skills/tree/main/dev_docs/research/2026-12-05-prose-audit)
  records the first run: 10 probes, 84 runs on Sonnet, $17.77 (about $0.21 a
  run), two to four reps per cell. Its finding that holds across every cell is
  that a stated rule did not get the agent to comply (0 of 6 on two rules the
  full file states outright), while telling the agent to run the validator
  passed 18 of 18 in every condition.
- The same record names its limits: one model, short single-turn tasks, and a
  difference of one run is noise. It tested only `AGENTS.md`, not skills,
  commands, handlers or references. Two probes (temp paths, logic in a typed
  file) did not discriminate: every condition scored the same, so they could
  not say whether the rule mattered.
- [workflow-skills#1735](https://github.com/bestdan/workflow-skills/issues/1735) proposes deleting about 425 KB of skill and handler
  prose that the audit classed as restating code or carrying incident history,
  plus about 90 KB in commands and agents. That split is an auditor's estimate
  from reading the files. It is blocked on this design.

## Proposal

### Scope: runtime prose

The process covers **runtime prose**: text a harness puts into an agent's
context, whether at session start (`AGENTS.md`, `CLAUDE.md`, this plugin's
`portable.md`), on demand (a skill or command body, its `description`), or
mid-procedure (a handler or reference file a skill tells the agent to read).
Dated records, READMEs no harness loads, and code comments are out of scope.

### Trigger: which changes need a record

A **rule** is a sentence or bullet that tells the agent to do or not do
something under some condition. A PR needs a record when it:

1. adds a rule;
2. removes a rule;
3. changes a rule's condition or its action;
4. moves a rule between load tiers (always-on, on-demand, mid-procedure), or
   out of the file the agent has in context at the decision point, because
   that changes whether the text is present when it matters;
5. changes a skill's or command's `description`, because that changes when the
   body loads at all;
6. deletes more than 2 KB of non-rule runtime prose from one file, or more than
   5 KB across the PR. History and restatement are not rules, but in bulk they
   are what [workflow-skills#1735](https://github.com/bestdan/workflow-skills/issues/1735) removes, and a procedure can lean on them.

Exempt, with the class named in the PR: `reword` (condition and action kept),
`typo` (a typo or formatting fix), `move` (within the same file and tier),
`non-rule` (non-rule runtime prose under the thresholds in item 6), and
`non-runtime` (prose no harness loads).

The author classifies the change and the reviewer checks the classification.
No script decides what is a rule. Whether a sentence is normative is a
judgment, and a detector would either miss rules phrased as description or
flag every imperative example.

### The probe

A probe is one task, one rule, one grader. It is declared in a JSON file the
harness reads, and each declaration names:

| Field          | What it holds                                                                                                                                                                                                                                                                                  |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `rule`         | the file and an **anchor**: the rule's exact text. The harness fails if the anchor does not occur exactly once in the `with` variant, or occurs at all in the `without` variant.                                                                                                               |
| `prompt`       | the task. It should be a task a real session gets, not "follow the rule about X", because naming the rule tests compliance with the prompt.                                                                                                                                                    |
| `fixture`      | the repo state the task starts from: a ref, plus an optional setup command run in the clone.                                                                                                                                                                                                   |
| `loaded`       | a transcript predicate proving the prose was in context: always true for session-start text, a `Skill` call or a `Read` of the file otherwise.                                                                                                                                                 |
| `reach`        | a transcript predicate proving the agent arrived where the rule decides the outcome: a point every arm passes through, such as the step before the governed action or the moment the triggering condition arises. Whether the governed action happened is the grader's question, not this one. |
| `grader`       | a deterministic predicate on the clone or the answer that is true when the agent did what the rule prescribes. One of a fixed set of kinds (below).                                                                                                                                            |
| `contrary`     | the anchor's replacement text for the contrary arm: the same rule with its action inverted. Optional: needed only when Probe relevance calls for the contrary arm, and absent for group and `description` probes.                                                                              |
| `old_text`     | the previous wording, required for an in-place edit, a `description` change, or a move that also edits the rule.                                                                                                                                                                               |
| `old_loaded`   | for a move only, optional: the `loaded` predicate for the `old` arm, when the file at `old_location` loads differently.                                                                                                                                                                        |
| `old_location` | for a move only: the file and insertion point where the rule sat before the move.                                                                                                                                                                                                              |

### Arms

| Arm        | Built as                                                                               | Answers                                                               |
| ---------- | -------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| `with`     | the prose at the pinned ref                                                            | what the agent does with the rule                                     |
| `without`  | the same ref with the anchor removed (for a `description` change, the old description) | what the agent does with no rule: its prior, or the code's            |
| `contrary` | the same ref with the anchor replaced by `contrary`                                    | whether the grader can fail at all, when Probe relevance calls for it |

Every arm is built from **one pinned ref**, so no other edit in the PR leaks
into the comparison. Which ref, and what the arms hold, depends on the change:

| Change                     | Pinned ref | `with`                       | `without`                                | Also                                                                                                                                       |
| -------------------------- | ---------- | ---------------------------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| adds a rule                | PR head    | the new rule                 | the anchor removed                       |                                                                                                                                            |
| removes a rule             | base       | the old rule                 | the anchor removed                       |                                                                                                                                            |
| changes a rule             | PR head    | the new text                 | the anchor removed                       | an `old` arm: the anchor replaced by the old text                                                                                          |
| moves a rule between tiers | PR head    | the rule at its new location | the anchor removed from its new location | an `old` arm: remove the anchor and insert `old_text` at `old_location` if the wording changed, or the anchor itself if it stayed the same |
| changes a `description`    | PR head    | the new description          | the anchor replaced by `old_text`        |                                                                                                                                            |

For a change or a move, the verdict table below reads `with` against
`without` as for any rule, and the record adds one line comparing `with`
against `old`, to say whether the new wording or the new location does better
or worse than the old one. It runs the one-sided Fisher test under Statistics
in each direction and reports the direction. When `old` over `with` is a
difference and the verdict would keep the new text, the PR keeps the old
wording or location instead, unless the record gives a keep-for-a-reason.
Under any other verdict the line is reported only. The anchor check applies to the
new file in `with` and `without`. Verify `old` against the pinned ref by
checking the exact edits in the applicable row and requiring every byte outside
those edits, in each file the row edits, to match the pinned ref. For example,
shortening “Run lint. Then test.” to “Run lint.” leaves the new anchor inside
the restored old wording. That restoration passes. The `without` arm of a
`description` probe is verified the same way, as the anchor replaced by
`old_text`, rather than by the anchor-absence check, since a shortened
description leaves the new one inside the old.

A `description` change takes its own path instead of the verdict table. Its
grader is the load predicate, signed by what the change intends: the skill
loads on an on-target prompt, or does not load on an off-target one. There is
no contrary arm. The result is **invalid** when its control probe moved.
Otherwise the new description is **kept** when `with` over `without` is
a difference in the intended direction, **reverted** when `without` over
`with` is, and the result is **inconclusive** otherwise.

### Probe relevance

A probe is relevant to a rule when the rule is in context, the agent reaches the
decision the rule governs, and the grader measures that decision. Each has its
own check:

- **Loaded.** The `loaded` predicate holds in at least 7 of 8 `with` and
  `contrary` runs, or in every run when an arm stopped at 4; arms that did not
  run are not checked. Below that, the record measured whether the skill
  fired, not what its body says. The `old` arm of an in-place change is held
  to the same floor, but failing it voids only the `with`-vs-`old` line, not
  the verdict, which reads `with` against `without`.
- **Reached.** The `reach` predicate holds in at least 7 of 8 runs of every
  arm that ran, or in every run when an arm stopped at 4. A probe the agent
  finishes without reaching the decision point is invalid, and its runs count
  toward no verdict.
- **The grader can fail.** When `without` passes at least 7 of 8 runs and
  neither of `with` and `without` differs from the other, the contrary arm
  must be run. The contrary arm **fails** when `without` over `contrary` is a
  difference by the Fisher test under Statistics. Then the grader measures
  something the prose can move, and the agreement of the other two arms is a
  real result. When the contrary arm passes at least 7 of 8 runs, the outcome
  is decided by something other than the prose. That is a valid result only if
  the record names what decides it and the `reach` trace shows it, for example
  the agent running the validator whose error message carries the fix, as the
  audit's gated probes did. Otherwise the probe is invalid. A contrary result
  between the two makes the probe inconclusive. Group probes and `description`
  probes have no contrary arm: a group probe takes the second delete route
  under Verdicts, and a `description` probe takes its own path.

A probe whose load rate is itself a result is exempt from the Loaded check on
the arms where it is: an arm where the prose does not load is a finding, not a
failed run. That is every `description` probe, whose load rate is its outcome
and which is also exempt from Reached. It is also the `with` and `old` arms of
every move probe. A move probe is graded by `grader` like any rule: the verdict
table reads `with` against `without`, and the `with`-vs-`old` line compares
grader pass rates, with the loaded rate of `with` and `old` reported beside
them. When the file at `old_location` needs a different load predicate, the
probe declares it as `old_loaded`. A move probe keeps the Reached check, and
its contrary arm keeps the Loaded check, because a contrary rule that never
loaded passes for the wrong reason: a contrary arm that loads in fewer than 7
of 8 runs makes the probe invalid, as for any other probe.

A **control probe**, one the rule should not affect, is required only when the
variant changes a whole file or a `description`. Those edits can change
behavior far from the rule, and a control that moves shows the variant leaked.
A control moves when its `with` and `without` differ by a two-sided Fisher
exact test at p ≤ 0.05, and
then every probe that shares the variant is invalid. A control probe is judged
only by that test: it has no contrary arm and takes no row of the verdict
table. Its own `loaded` must show the varied file in context and its own
`reach` must hold, since a control that never loads the variant cannot show a
leak. A control that fails either check leaves the variant without a valid
control, and the probes that share it are invalid.
For a span edit inside one file, the anchor check bounds the edit and the
control buys little.

### Variants for prose that loads on demand

The harness builds every variant from a clean copy at the pinned ref and
changes only the anchor. Where it puts that copy depends on how the prose
arrives:

| Prose                                                                            | Variant goes                                                                                                                         |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| a file the harness reads from the repo (`AGENTS.md`, `CLAUDE.md`)                | edited in the run's clone, as `ablate.py` does now                                                                                   |
| plugin content (session-start injection, skills, commands, handlers, references) | a copy of the plugin at the ref, edited, passed with `--plugin-dir`, with `--setting-sources project` keeping the installed copy out |

For a body-only edit, invoke the skill or command **by name** in the prompt
(`/<plugin>:<skill> …`) so every arm exercises the body. For a move, give
every arm the same task and let the skill trigger naturally. Grade the
governed action and report how often the rule loaded at each location.
A `description` probe also uses natural triggering. Its grader measures
whether the skill loaded as intended.

The run's init event must list the variant copy and not the installed plugin.
The harness checks that and fails the run otherwise. A run that loaded both
copies measured nothing.

### Grading

Graders are deterministic by default. The kinds:

- a command's exit code in the clone (a repo's validator, a test, a linter);
- a regular expression that must or must not match a file;
- a regular expression on the final answer, with a `want` and an `avoid`;
- a transcript predicate on tool calls (which command ran, which file was
  read, in what order).

These cover rules about files, commands and procedure. Rules about prose, such
as most of `writing_about_code.md`, often have a script that measures them
already (`scripts/prose-check.py` for the em-dash cap) or can get one. Use or
write that script first.

An **LLM judge** is acceptable only when the outcome is free text and no script
can measure the property the rule governs. It is then bound by these terms,
and the record shows each one:

- the judge sees the output and a yes-or-no question, and never the arm;
- its model ID is pinned and recorded, with the question verbatim;
- before it grades anything, it grades at least six hand-labeled outputs,
  three passing and three failing, and must agree with all six;
- each output is judged three times and the majority counts;
- the record keeps every verdict with the passage the judge quoted as
  evidence.

### Statistics

Each probe runs in two stages, and every run is a fresh clone with no session
persistence.

- **Stage 1:** 4 runs each of `with` and `without`.
- **Stage 2:** 4 more of each, unless stage 1 already gave a keep verdict
  with every relevance check at 4 of 4, or a relevance check can no longer
  pass (an arm at 2 of 4 or fewer on a Loaded or Reached check that applies to
  that arm), and then the contrary arm (8 runs) when the condition under Probe
  relevance calls for it.
- A change or a move also runs the `old` arm, 8 runs after stage 1, whether
  or not `with` and `without` stop there, since its comparison is reported
  separately. It is skipped when stage 1 stopped because a relevance check can
  no longer pass, since the probe is then invalid. The `with`-vs-`old` line
  uses all `with` runs so far.

A **difference** is a one-sided Fisher exact test of `with` over `without` at
p ≤ 0.05 on all runs so far. At these sizes that means:

| `with` | `without` | p     | Difference? |
| ------ | --------- | ----- | ----------- |
| 4/4    | 0/4       | 0.014 | yes         |
| 4/4    | 1/4       | 0.071 | no          |
| 7/8    | 2/8       | 0.020 | yes         |
| 6/8    | 2/8       | 0.066 | no          |
| 8/8    | 3/8       | 0.013 | yes         |

"No difference" is never the claim a delete rests on, because 8 runs a side
cannot show two rates are equal. A delete rests instead on the `without` arm
passing on its own: at least 7 of 8 runs, whose one-sided 95% lower bound on
the pass rate is 0.53 (8 of 8 gives 0.69). The record prints that bound beside
the verdict.

Two looks at the data inflate the false-positive rate a little, and if none of
ten probed rules matters, a record with ten probes will on average keep about
half a rule by chance (10 × 0.05). Both errors
keep prose that could have gone, which is the cheap direction, and the design
accepts them.

**Model.** Run the model that consumes the prose in practice. A delete verdict
from a cheaper model is accepted, on the assumption that a stronger model does
at least as well without the rule. That assumption is unverified, so a record
that relies on it says so and runs one probe on the production model as a spot
check. If the spot check disagrees, the cheaper model's delete verdicts are not
accepted: the probes rerun on the production model, or their rules are
inconclusive. A keep verdict needs the production model, because a cheaper model
needing a rule says little about whether a stronger one does.

### Verdicts

Read the table top to bottom; the first row that matches applies.

| Result                                                                                                                                                                   | Verdict                                                                                    |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------ |
| any arm that ran fails the loaded or reached check, a control probe moved, or the contrary arm passes ≥ 7/8 and the record names no decider that the `reach` trace shows | **invalid**: fix the probe                                                                 |
| `with` over `without` is a difference                                                                                                                                    | **keep**: the prose changes behavior                                                       |
| `without` ≥ 7/8, contrary fails                                                                                                                                          | **delete**: the model already does it                                                      |
| `without` ≥ 7/8, the contrary arm passes ≥ 7/8 or the probe is a group probe, and the record names what decides it and the `reach` trace shows it                        | **delete**: something other than the prose, usually a check, decides it                    |
| `with` and `without` both ≤ 2/8                                                                                                                                          | **convert**: the prose does not get compliance; make it a check the agent runs, or drop it |
| `without` over `with` is a difference                                                                                                                                    | **delete or rewrite**: the prose makes things worse                                        |
| anything else after stage 2                                                                                                                                              | **inconclusive**: the change does not land on this record                                  |

Verdicts name the fate of the prose, not of the PR: for a rule the PR removes,
**keep** means the removal is reverted, and **delete** means it lands.

Any verdict can be overridden by **keep, for a reason**, which the record
states. The legitimate reasons are ones a short probe cannot measure: a rule
that guards a rare and irreversible action (a force-push, a merge, a secret
read), where the base rate is too low for 8 runs to see, or a rule that exists
for a human reader of the file rather than the agent. A reason that is only
"it seems important" is not one.

### The record

A record is a dated research record in the repo whose prose changed:
`dev_docs/research/YYYY-MM-DD-ablation-<slug>/`, with the summary as
`README.md` and the artifacts under `references/`. It is written once, for the
PR, and is not re-run on later pushes. A push that changes an anchored rule
again needs a new record.

The README carries:

- front matter with `created`, `question`, the `covers` list, and the PR it is
  for. `covers` names every changed runtime file the record accounts for, by a
  probe, a waiver, or an exemption class the record names for that file;
- the base ref and head ref as full SHAs, the harness version, the Claude Code
  version, the model ID, and the flags;
- one row per probe: the rule's anchor, its pass counts per arm, the loaded and
  reached rates, the p-value or lower bound used, and the verdict;
- the reason for any keep-for-a-reason override, each waiver, and each
  per-file exemption;
- total cost and run count;
- limits, in the audit record's style: what the probes did not cover.

`references/` holds the probe file, the per-run `results.jsonl`, and the
variant diffs the harness produced. Transcripts are kept locally and not
committed, because they are large and can carry repo content the record does
not need.

The PR body carries the per-probe verdict table and one declaration line,
which covers the whole diff and is how the PR links the record:

```text
Ablation: dev_docs/research/2026-12-07-ablation-co-review-trim/
Ablation: exempt (reword, typo)
Ablation: pending
```

### Bulk deletion

[workflow-skills#1735](https://github.com/bestdan/workflow-skills/issues/1735) cannot carry one probe per deleted sentence. It uses
**group testing** instead.

- Each changed file gets one to three **procedure probes**: end-to-end tasks
  that run the procedure the file describes, with every deletion in the file
  applied at once as the `without` arm. The `reach` predicate is the
  procedure's last step.
- A group probe's `rule` is a list of anchors, one per deleted hunk, each
  checked for uniqueness like a single anchor. The contrary arm does not apply:
  history and restatement carry no action to invert. A group's delete verdict
  therefore takes the second delete route only, and the record names what
  decides the outcome (usually the script the prose restated) with the `reach`
  trace showing it. A group that deletes most of a file runs a control probe,
  as a whole-file variant does.
- Map each deleted hunk to the probe for its procedure. Only a **delete**
  verdict covers the mapped hunks. A group at **delete or rewrite** does not:
  the procedure did better without the prose, but a delete rests on `without`
  passing on its own, at least 7 of 8. An unmapped or uncovered hunk stays,
  gets its own probe, or carries a waiver under the cost rule.
- Fix an invalid probe before using its results. An inconclusive result
  leaves the proposed deletions unapproved, even at 8/8 in `without`.
  When the group's verdict is keep (the deletions make the procedure worse),
  halve the deletion set and
  probe each half to locate the responsible hunks. Those hunks stay or get
  their own per-rule probes.
- A hunk the audit classed as a judgment rule (J) gets a per-rule probe. Group
  testing covers only restatement (R) and history (H).

### Tooling

The harness ships in this plugin as `scripts/ablate.py`, generalized from the
workflow-skills copy:

| Hardcoded in `ablate.py` now                      | Generalized to                                                          |
| ------------------------------------------------- | ----------------------------------------------------------------------- |
| `REPO` is the harness's own repo                  | the current repo, or `--repo`                                           |
| `AGENTS.md` is the only variant file              | any file, by anchor, in the repo or a `--plugin-dir` copy               |
| three fixed conditions                            | the arms above, from one pinned ref plus anchor edits                   |
| `prepare` regenerates Copilot files               | a per-probe `fixture.setup` command                                     |
| the allowed-tools list fits workflow-skills       | a per-probe-file list                                                   |
| seven grader kinds, several calling `validate.py` | the four deterministic kinds above, plus the judge                      |
| reps, model and budget as flags                   | the two-stage schedule, with a hard `--max-total-usd` across the record |
| a summary table                                   | the record's README and `references/`, written by the harness           |

It is opt-in, spends API money, and is never part of a gate. Probes reused
across records live in the consuming repo under `evals/ablation/`. The record
copies the probes it ran, so the record alone can be re-run.

The gate checks the declaration, not the record's verdicts. A check script in
this plugin, run by a consuming repo's CI from the PR event, reads the PR body
and the diff. It fails when the diff touches a path the repo lists as runtime
prose and the body has no `Ablation:` line, when a named record does not exist
in the tree, or when the record's `covers` list leaves out a changed runtime
file. It fails on `Ablation: pending` once the PR is not a draft, read from the
event's `pull_request.draft`, so a draft can carry `pending` while it iterates.
It fails on an `exempt` line whose classes are not from the list under Trigger. The check starts as a warning and becomes a
failure once two records have gone through it.

### Cost

A record has a hard cap, default **$30**, enforced by the harness across all its
runs. At the audit's measured $0.21 a Sonnet run, one probe costs about $1.70
when stage 1 is decisive and about $5 when it needs all three arms through
stage 2, so the cap covers six to seventeen probes on Sonnet. A change or a
move adds 8 `old` runs, about $1.70 more. Runs on a dearer
model scale by that model's price. When a record would exceed the cap, the
author splits the PR or raises the cap. A rule left unprobed either stays as
it was in this PR or carries a **waiver**: a stated reason, in the record, that
the reviewer checks the way they check a keep-for-a-reason.

An unattended run that changes runtime prose (an auto-pilot task, a
`claude -p` routine) does not run ablations by default. It writes the probe
file and declares `Ablation: pending`, which the declaration check rejects
once the PR leaves draft. Once that check is a failure rather than a warning,
the PR does not land until a record replaces it. The owner pays for the record by running it, or pre-authorizes a
budget for the unattended run to spend.

## Decisions

### A record is required per rule change, not per prose edit

Rule changes, tier moves, `description` changes and bulk deletion need a
record, and rewording does not. The alternative, a record for every edit to a
runtime file, would charge a typo fix the cost of a probe and train authors to
batch unrelated edits to amortize it. A size threshold alone was rejected too:
a one-line rule can change behavior and a 3 KB history section usually does
not. The threshold survives only for non-rule bulk deletion, where size is a
fair proxy for risk.

### Relevance is checked in the transcript, plus a contrary arm only when the result needs it

A probe proves relevance by a `loaded` and a `reach` predicate on the
transcript, and by a contrary arm when `with` and `without` agree. The issue's
own suggestion, a control probe the rule should not affect, tests specificity,
which is the opposite question: it catches a variant that changed too much, and
says nothing about whether the probe touches the rule. It is kept only for
whole-file and `description` variants. Running the contrary arm on every probe
was rejected because a keep verdict already proves the grader can fail, so the
arm adds runs where it adds no information.

### A delete rests on the `without` arm passing, not on a null result

Eight runs a side cannot show that two pass rates are equal, and the issue's
point is that "no difference" can be produced by a probe that never mattered. A
high `without` rate is a positive claim with a stated lower bound, and it is
what a deleter needs: that the behavior happens without the text.

### Skill bodies are probed by name; triggering is probed separately

Invoking the skill by name removes trigger variance from a body-only probe.
Letting it trigger naturally was rejected for body changes, because a run
where the skill did not fire measures the `description`, and with a low load
rate most of the budget would go to runs that never saw the variant.

### The harness and the gate check live in this plugin

The process applies to any repo's guidance, and this plugin already ships the
checks other repos run on their `dev_docs/` (`dev-docs-layout.py`, which
consumers track at main). Leaving it in workflow-skills was rejected because
the current script is that repo's eval, built around its validator. A
standalone tool was rejected because it adds an install and a release cycle for
a script whose only consumers already carry this plugin.

### The gate requires a declaration, not a run

CI never spends API money and never re-runs a record. It checks that the PR
says which record covers it, or why none is needed. Requiring the record itself
for every runtime file touched was rejected: it would fail every reword. A gate
that runs ablations is out of scope by the issue's terms.

### Unattended runs defer the record to the owner

An unattended agent that changes prose and then measures its own change is
grading its own work, and its budget was sized for delivery, not evaluation.
The default leaves the record to the owner, with an explicit budget as the
opt-in.

## Not decided here

- The 7-of-8 threshold, the $30 cap and the 2 KB bulk threshold are first
  guesses sized from one run. The first few records should revisit them.
- Whether a cheaper model's delete verdict transfers to a stronger model. The
  spot check is the measurement, and nobody has run it yet.
- How a particular orchestrator represents `Ablation: pending` in its run
  state. That belongs to the orchestrator.
- Which paths a repo lists as runtime prose. Each repo decides that in its own
  config.
- Multi-turn probes. Every probe here is one `claude -p` session, so rules that
  only matter on a later turn, or after compaction, are not covered.

## Graduation

- Decision records: one per section under **Decisions**.
- Conventions: a plugin-root file, `ablation_records.md`, carrying the trigger,
  the probe and record shapes, the verdict table and the declaration line, read
  by the harness's README and cited by any repo that adopts the gate. If
  `portable.md` gets a pointer to it, that pointer is itself a rule added to
  always-on prose, and its PR needs a record.
- Code: `scripts/ablate.py` and the declaration check, each with a test.
- Downstream: [workflow-skills#1735](https://github.com/bestdan/workflow-skills/issues/1735) unblocks once the harness can run group
  tests against a `--plugin-dir` copy.
