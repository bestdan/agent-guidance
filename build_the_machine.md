# Use the LLM to build the machine, not to be the machine

"The model" here means a large language model (LLM), reached through an agent
such as Claude Code or Codex, or through a provider's API.

Use the model freely to _make_ things: exploring a problem, drafting, writing
scripts, tests, and tools. Before putting a model on the _runtime path_ of
anything that recurs, check it against the criteria below. The runtime path
means a model call that happens every time the process runs, rather than once
while you build it. Turn a task into deterministic code when an agent does the
same shape of it a third time, it recurs often enough to be worth scripting, and
the steps have stopped changing. Keep the model for the parts that need
judgment. Keep what you build portable, so you can switch agents or models when
you need to.

The failure this guards against is reaching for the agent by default. That means
leaning on a model for work that a script would do faster, the same way every
time, offline, and for anyone. The model's help while you build is spent once,
and what it leaves behind keeps working whatever happens to the model. A model
on the runtime path brings its latency, its variance, its outages, and its bill
to every run.

## Why

### Reliability

- **Latency.** A script returns in milliseconds. An agent loop takes seconds
  to minutes, every time.
- **Repeatability.** A script gives the same output for the same input. A
  model can give a different one, and "why did Tuesday's run differ?" may
  have no answer.
- **Drift.** You can version the prompt but not the model behind it. Pinned
  model versions exist, but the provider retires them on its own schedule. An
  upgrade then changes behavior while your prompt and code stay the same.
- **Availability.** Outages and rate limits on the provider's side become
  your outages.

### Independence

- **Portability.** A script runs for anyone who has the repo and its declared
  dependencies. That includes a teammate with no LLM subscription, a CI runner,
  and a machine with no network. It needs no LLM login, API key, or account. A
  workflow that only works through an agent only works for people who have that
  agent.
- **Knowledge stays legible.** Code's behavior is fixed by its text, so reading
  it tells you what it will do; reading a prompt does not. If the only
  description of a process is "ask the agent," the team loses the ability to
  reason about it. It finds that out when the agent is wrong or unavailable.
  This holds only if someone has read the script: an agent-written script nobody
  reviewed is as opaque as the agent.
- **Fungibility.** Switching agents or models — for price, for capability, or
  during an outage — should be a configuration change, not a rewrite. Harness
  features such as Claude Code's hooks, skills, and rules are worth using. But
  each is written for one vendor's agent, and logic that lives only there leaves
  with that vendor.

### Cost

- **Repetition flips the math.** One agent call is cheap next to an hour of
  engineering time. The same call running on every commit, every ticket, or
  every morning is a recurring bill. When the work is mechanical, paying it
  again and again buys nothing a script would not give you once.
- **Pricing is not ours to control.** Flat-rate plans in particular may cost the
  provider more than they charge heavy users. A workflow, a habit, or a product
  that only makes sense at today's prices and limits is a risk, even if prices
  fall overall.

## Criteria

Ask each question about a model call on the runtime path. A "no" is a warning
sign.

| Criterion  | Question                                                                   | A "no" means                                     |
| ---------- | -------------------------------------------------------------------------- | ------------------------------------------------ |
| **Need**   | Does it need something a script cannot do: messy input or judgment?        | Deterministic code could do the whole job        |
| **Diff**   | If two runs on the same input disagreed, would that be harmless or caught? | Silent inconsistency in something that matters   |
| **Outage** | Could the work continue if the model were unavailable for a day?           | The work stops, with no fallback                 |
| **Share**  | Can a teammate with no LLM subscription or login of their own run it?      | Only people with their own LLM access can run it |
| **Swap**   | Could you move it to another agent or model by changing configuration?     | It is locked to one vendor's harness             |
| **10x**    | Is it still worth it at ten times the price, or under a hard rate limit?   | It only pays off at today's prices and limits    |

A warning sign is not a veto. It is a reason to shrink the model's part until
only the judgment step depends on it. The exception is Diff: if an
inconsistency would be silent and would matter, add human review or keep the
model off the runtime path.

## When the model belongs on the runtime path

This is a principle about where the model sits, not against using it. A model
earns its place at runtime when at least one of these holds:

- The input is messy enough that a parser would be more brittle than the model.
- The task needs judgment: triage, summarizing, classifying, reviewing.
- The task runs too rarely to be worth scripting.

It must **also** be true that a failure is cheap and visible, or that a human
reviews the output.

Even then, keep the model's job narrow. Let code do the fetching, filtering,
and formatting around the call, so that only the judgment depends on the
model.

## In practice

- **Graduate repeated work into a script.** Do this when you notice an agent
  doing the same thing a third time, often enough to be worth scripting, and the
  steps have stopped changing. Have the agent write the script, have a person
  read it, then run it. Add a test when the script will last and could regress;
  a throwaway script does not need one. A script costs maintenance too, and
  scripting a process that is still evolving freezes the wrong version.
- **Keep the harness layer thin.** A hook should call a script that also runs
  from the command line. A rule or skill should point at guidance written in
  plain markdown that any agent can read, such as an `AGENTS.md`. Use a feature
  that exists on only one platform when it earns its place, but know what you
  would rebuild if you switched.
- **Have the agent call tools, not imitate them.** An agent that runs the
  test suite is better than one that reasons its way through what the tests
  would have said.
- **Leave the deterministic part behind.** The useful result of an agent session
  is a script, a test, or a doc that works without the agent. A transcript of
  the agent doing the task is not.
