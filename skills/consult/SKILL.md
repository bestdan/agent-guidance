---
name: consult
description: Get a blind second opinion from a fresh agent at the same model tier or higher, returned with a calibrated confidence per decision. Use it BEFORE putting decisions to the user — before an AskUserQuestion, a "things that need your call" or "open questions" list, or any reply that ends by asking the user to choose — so that agreed, reversible calls get made and only the real ones reach the user. Also use when the user says "consult", "/consult", "second opinion" or "sanity check this", and on your own call when a second fix attempt has failed, when you are choosing between approaches just before something hard to undo, or when the user asks "are you sure?". Not for facts only the user knows, pure preferences, or lookups you can just do.
---

# consult

Asks the `agent-guidance:consultant` agent for an independent verdict on one
decision or a batch of them. The consultant starts with no context and reads the
repo itself. For each decision it returns a verdict, a confidence percentage,
and the crux the verdict turns on.

Its main use is as a filter in front of the user. Their attention is the
scarcest thing in a session. A call that you and a fresh agent agree on, and
that is cheap to undo, does not need it. The value comes from independence, and
most of what follows protects it.

## Which decisions to consult on

Take every decision you were about to put to the user, except the ones no agent
can answer. Those are a fact about the user (a budget, a deadline, who owns
something), what they intend or require, or a pure preference that matters.
These exceptions go to the user directly, without a consult. A low-stakes
preference goes to neither, as the next section says.

Outside that, consult on your own call when you have a concrete reason to doubt
it:

- A second fix attempt has failed.
- You are choosing between approaches just before something hard to undo.
- The user asked "are you sure?".

### Low-stakes calls never reach the user

Before the brief, sort out the decisions that do not matter. A decision is
**low-stakes** when all three hold: every option leaves the work correct, it is
cheap to undo (step 4 defines that), and nothing outside the session depends on
which way it goes. Wording, ordering, naming within a change, and whether a
sentence leads with the rule or the example are the usual cases. A decision that
changes behaviour, correctness, an interface, scope, or cost is not low-stakes,
however small it looks.

Decide a low-stakes call yourself on your leaning, and do not consult on it or
ask about it. List it in a line under **Decided without asking** (step 5) so the
user can overturn it. This includes taste: a low-stakes preference is not a
reason to interrupt the user, even though a high-stakes one is.

## 1. Write down your leaning, and keep it out of the brief

For each decision, record which option you would pick and how sure you are,
before the `Agent` call goes out. A line in your reasoning is enough, such as
`D2 leaning: B, ~65%`, or `D2 leaning: none`. Step 4 compares against it, and a
leaning reconstructed after reading the verdict is no longer independent of it.

Do not put any leaning in the brief, yours or the user's. A consultant that
sees a pick tends to anchor on it, and then its agreement tells you nothing.
The leaks are subtle: listing the favourite first, describing one option in
more detail, calling one "the current plan".

## 2. Write a self-contained brief

The consultant has seen none of this conversation. Give it:

- **The decisions**, numbered `D1`, `D2`, … even when there is only one, each
  with a clear answer shape. If you cannot state one as a decision, it is not
  ready to consult on.
- **The options** for each, stated neutrally and at comparable length. The
  consultant is told it may reject all of them.
- **Constraints** that rule things out: deadlines, compatibility, conventions
  the user has stated, what has already been tried and why it failed.
- **Where to look**: absolute file paths, commands, PR or commit references.
  Point at evidence rather than summarising it, so the consultant checks it.
- **What you have verified**, separately from what you believe.

A brief that worked, from a real consult:

```
D1: in /path/to/repo/skills.test.sh, should the PyYAML `yaml.safe_load`
second-opinion check on skill front matter be (A) kept as is, or (B) removed,
leaving only the hand-written plain-scalar validator? You may reject both.

A: keep both checks. The hand-written validator runs, and yaml.safe_load parses
the same front matter as an independent second opinion.
B: delete the PyYAML check. The hand-written validator is the only check.

Where to look: skills.test.sh and skills-selftest.test.sh, and any CI config
showing whether PyYAML is available where the tests run. `git log` for history.

Verified by me: nothing beyond the file names. Treat the rest as claims.
```

## 3. Pick the model: same tier or higher

Read your own model from your system prompt. If it names more than one model,
the line giving your exact model ID wins. Then walk this ranking, which spans
providers. Each row is a model line, not a version, so a release on either side
does not make it stale. Edit this table, and only this table, when the order
changes.

| Rank, highest first | Model line | Provider | Dispatched through        |
| ------------------- | ---------- | -------- | ------------------------- |
| 5                   | `fable`    | Claude   | the `Agent` tool          |
| 4                   | `astra`    | OpenAI   | Codex, as "To Codex" says |
| 3                   | `opus`     | Claude   | the `Agent` tool          |
| 2                   | `sonnet`   | Claude   | the `Agent` tool          |
| 1                   | `haiku`    | Claude   | the `Agent` tool          |

Pick the next row above your own that this machine can use, and skip a row
when either is true:

- **It is on the machine's skip list.** The file
  `$HOME/.config/agent-guidance/consult-skip` lists model lines this machine
  cannot or must not use, one per line (`fable`, `astra`); blank lines are
  ignored. Read it before picking. A missing or empty file skips nothing. It is
  the only way to rule out a model that the `Agent` tool still offers but
  cannot run, or that runs where it should not. "Adding to the skip list"
  below says when a row goes on it.
- **Nothing here dispatches to it.** A Codex row needs three things:
  instructions for running Codex non-interactively, a way to run it as "To
  Codex" requires (read-only, in a fresh session), and a Codex model of the
  row's own line. Skip it when any of these is missing.

With nothing usable above your own row, pass your own model, unless the skip
list names your own line too: then the consult has failed (below). Never pass
a lower row — a weaker consultant's agreement is not a second opinion.

If the dispatch fails, go on in this order:

1. The next usable row above the one that failed that this consult has not
   tried yet. Repeat this step while such a row remains.
2. Your own model, unless the skip list names your own line or it has already
   failed.
3. Otherwise the consult has failed: never try a lower row.

When the consult has failed, a decision headed to the user goes to them without
a verdict. One that was your own call stays yours, and you report it as
unconsulted.

A dispatch fails on an error, or on a reply that lacks a **Verdict** or a
**Confidence** for any decision in the brief, judged on format alone. An answer
you dislike is not a failure.

Whenever the next row above yours did not answer, say in the report (step 5)
which model did, and name each row passed over with its reason.

### Adding to the skip list

Some refusals will repeat next time: the model does not exist, or this account
or machine may not use it. Only those put a row on the list. A timeout, a rate
limit, an overload, a network error or a malformed reply can pass, so none of
those does.

After a refusal, let the fallback above run first, then offer to add the
refused line. With the user present, ask once per refused line in a session,
quoting the error, and let a no stand for the rest of the session:
"`fable` was refused here (<error>). Add it to this machine's consult skip
list?" On yes, add the line to the file on a line of its own, creating the
file and its directory if they are missing. It takes effect at the next
consult, with no restart. In an unattended run, write nothing: put the offer in
the report instead, with the line to add. Removing a line undoes it.

### To a Claude model

```
Agent(
  subagent_type: "agent-guidance:consultant",
  model: "<the pick>",
  description: "Consult on <decisions>",
  prompt: "<the brief>",
)
```

### To Codex

The consult has to keep the three properties the consultant agent gives it:
a fresh context, no writes, and the return format step 4 reads. So:

- **The prompt** is the body of `${CLAUDE_PLUGIN_ROOT}/agents/consultant.md`,
  without its front matter, followed by the brief. Those instructions carry the
  confidence anchors and the return format, so step 4 works unchanged.
- **A new, non-interactive session**, not a resume of one that has seen the
  conversation, and one that leaves no session behind.
- **A read-only sandbox.** The consultant's instructions forbid writes; the
  sandbox enforces it, where the `Agent` tool's subagent can only promise.

The row ranks OpenAI's Astra line, so the model has to belong to it. Use the
machine's Codex default when that default is an Astra model. Otherwise use an
Astra model id that the machine's instructions for running Codex, or Codex's own
configuration, name. Never pass an id you recall or guess. Skip the row when you
cannot tell, or when the machine offers no Astra model.

How to run Codex that way (the command, its flags, timeouts, which model ids
the account accepts) is machine-local: follow your own instructions for it.
This plugin names none, because they change with the CLI and the account.
`${CLAUDE_PLUGIN_ROOT}` is the plugin's installed directory; under
`--plugin-dir` it is the checkout itself.

## 4. Act on each verdict

The consultant returns, per decision, **Verdict**, **Confidence**, **Basis**,
**Crux** and **Couldn't check**. Before trusting a number, read its Basis: a
high confidence resting on "from the brief" lines is your own claim reflected
back. When the crux is cheap to verify, verify it.

Then compare each verdict with your leaning. A `leaning: none` counts as
agreement when the consultant is at 70% or above, and as disagreement below.

| The decision was…  | Outcome                                | Do this                                                   |
| ------------------ | -------------------------------------- | --------------------------------------------------------- |
| headed to the user | agree, consultant ≥ 70%, cheap to undo | Decide it yourself; report it as decided (step 5).        |
| headed to the user | agree, but hard to undo                | Ask the user, showing both picks.                         |
| headed to the user | consultant < 70%, or disagree          | Ask the user, showing both picks and the crux.            |
| your own call      | agree                                  | Proceed.                                                  |
| your own call      | disagree, consultant ≥ 70%             | Stop and put it to the user with both picks and the crux. |
| your own call      | disagree, consultant < 70%             | Keep your call; say you overrode the consultant, and why. |

**Cheap to undo** means an edit or revert inside this session puts it back. A
commit pushed to the user's own unmerged branch also counts, because a revert is
one more commit and the change has not landed anywhere. These are hard to undo,
however confident both of you are: anything else pushed or published, data
deleted, a message sent, an interface others depend on, or money spent.

**A verdict that calls itself taste is a low-stakes signal.** The consultant
caps a call no fact decides at 65%, so every taste call lands in the "< 70%"
row above. Before asking, recheck it against the low-stakes test in "Which
decisions to consult on". If it passes, decide it on your leaning (the
consultant's pick, if you had none) and report it as decided, not asked.

One consult per batch: every decision headed to the user goes in a single
brief. Do not consult the same decision again to get a different answer.
Rewording the brief and asking again after a disagreement is shopping for
agreement, which defeats the point. Consult again only when a materially new
fact turns up, and report both answers.

## 5. Report it

The user should see what was decided for them as clearly as what they are
asked. In the reply:

- **Decided without asking:** each one in a line — the decision, the pick, the
  consultant's confidence, and its crux quoted rather than paraphrased. A
  low-stakes call sorted out before the brief carries `low-stakes` in place of
  the confidence and crux it never had. One decided on the taste recheck in
  step 4 keeps the consultant's confidence and crux and is also marked
  `low-stakes`. These come first, so the user can overturn one before it
  matters.
- **Needs your call:** each remaining question, carrying your pick, the
  consultant's pick and confidence, and the crux.
- **Which model answered**, when it was not the next row above yours, with the
  reason each row was passed over. The reasons are:
  - The row is on the machine's skip list.
  - This machine has no instructions for running Codex.
  - There is no way here to run Codex read-only in a fresh session.
  - The machine offers no Astra model for Codex.
  - Its dispatch failed. Say which way, and whether the row was added to the
    skip list, offered for it, or declined.

Agreement under 60% is weak agreement; say so rather than presenting it as
confirmation. Keep the consultant's full answer out of the reply unless the
user asks for it.
