---
created: 2026-12-09
status: proposed
tracks: https://github.com/bestdan/agent-guidance/issues/145
---

# Ship rule enforcement beside the prose it enforces

The PR title and body guard that enforces `authoring_pull_requests.md` lives
in the owner's private machine-config repo, holds its own copy of every limit,
has drifted from the guide in four places, and does not run on Codex. This design moves that guard
here, makes a test hold the guide and the guard to the same numbers and lists,
and leaves the machine-local guards where they are. It also rewrites the
`portable.md` preamble so a rule names a check when this repo ships it, and
says how Codex is covered.

## What is true today

`../research/2026-12-09-rule-enforcers-outside-this-repo.md` has the
inventory. In short:

- The sweep found fourteen hooks and scripts. Only M1 copies rule text. M2,
  M3 and W1 cite the rule they enforce without copying it. M4 and M5 enforce
  something machine-local. M6 to M9, W2 and W3 enforce no rule of this
  plugin. M10 and W4 already read from the installed plugin.
- M1 is registered for Claude Code only.
- This repo's `codex/hooks.json` registers `SessionStart` alone, unverified on
  a live session.

## Proposal

### Per script

| ID                  | Recommendation                | Why                                                                                                                                                                                                                   |
| ------------------- | ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| M1                  | **Move here**                 | It enforces three files in this repo and copies all three. Nothing in it is machine-local: it reads the command and, for `--body-file`, a file.                                                                       |
| M2                  | **Move here**, after M1       | The rule is about git, and git behaves the same on every machine. A cloud container carrying the plugin gets no guard today.                                                                                          |
| M3                  | **Stay**                      | The harm is a permission prompt, and that exists only under a machine's allowlist. A session with no allowlist loses nothing to `GIT_EDITOR=true git …`.                                                              |
| M4                  | **Stay**                      | It enforces the machine's sandbox and its `gh` identity, both machine-local by the issue's own test.                                                                                                                  |
| M5                  | **Stay**                      | A plugin cannot install a git hook, and this one also stops a human at a terminal.                                                                                                                                    |
| W1                  | **Stay** in `workflow-skills` | It ships in a public plugin, so it reaches every machine that carries one. Its detection and its remedy are that plugin's worktree layout and `EnterWorktree`, and it cites `portable.md:111` rather than copying it. |
| M6 to M10, W2 to W4 | **Out of scope**              | Each enforces no rule of this plugin, or already reads it from here.                                                                                                                                                  |

### M1 here

`hooks/pr-body-guard.sh` with its program in `hooks/pr-body-guard.py`,
registered on `PreToolUse` for bare `Bash`, with the shell prefiltering on
`gh` and `pr` before python starts, the shape `hooks/gh-body-guard.sh` already
uses. A second handler under the same event takes the two
`mcp__github__*_pull_request` tools. The `--check <file>` mode moves with it,
so a workflow can lint a draft before `gh pr create`.

The guard's constants stay in the program. A test reads
`authoring_pull_requests.md` and fails unless the guide states the word
ceiling, every opener the guard denies, the marker and its own-line
condition, and the title-only gap. That makes drift a red check in the PR that
causes it, in either file.

The `the same N` pattern imports `SAME_N` from `scripts/insider_prose.py`
instead of copying it.

The private repo deletes its copy and its registration in a PR merged after
the plugin release that carries this. Until then both fire, and a bad body
gets two denials. That is noise, not harm.

### The `portable.md` preamble

`portable.md:27-29` says a rule enforced elsewhere "states itself and names no
mechanism". Replace it with two cases:

> A rule enforced by a hook or script this repo ships names it, and the file
> that states the rule states the check's limits and its override exactly. A
> rule enforced only by something this repo does not ship states itself and
> names no mechanism. Either way the rule stands wherever the check does not
> run.

`portable.md:120` already does the first for `hooks/gh-body-guard.sh`. The
`Limits` section in `authoring_pull_requests.md:12-26` then names
`hooks/pr-body-guard.sh`, the marker `<!-- pr-guard: allow -->` on a line of
its own, what it waives, and that a title-only edit has no waiver.

This is the describe-a-mechanism rule at `portable.md:103` applied, not an
exception to it: the mechanism is described in the repo that ships it.

### Codex

Codex gets the prose by concatenation, so the rule reaches it whatever
happens to the hook. For the check:

1. The guard takes a `--decision block` argument and prints Codex's
   `decision: block` shape with it, the way M7 does.
2. `codex/hooks.json` registers it on `PreToolUse` `Bash` in the same PR.
3. Until a live Codex session confirms the plugin's Codex hooks fire, the
   machine's own Codex hook file registers the plugin's script by its
   installed path. The code lives here, and only the registration is
   machine-local. It comes out once the plugin's own registration is
   verified.
4. The guide says the check runs on Claude Code, and on Codex where the
   plugin's hooks are registered, so a Codex reader does not take the prose
   for optional.

## Decisions

### A check on a published artifact denies, and has a hatch

`../conventions.md` gives a hook two shapes. A hook carrying guidance
advises with `additionalContext` and never denies. A hook enforcing a safety
rule denies and ships no override. M1 is neither: a reader can want a
600-word body, so by that test it is guidance, yet it denies, and it has a
marker.

Advising does not work here. `additionalContext` reaches the model after the
pending call runs, so the PR is already published when the advice lands, and
every reviewer has read the version that broke the limit. Choose a third
shape: a check whose subject is about to be published denies, names the rule
broken, and offers one marker that waives the check and is visible in the
published text. `portable.md:104`'s "prefer a check that reports to one that
blocks" stays true for everything else.

Rejected: converting M1 to advise, which lets the publish through and tells
the author afterwards.

### The guide is checked against the guard, not generated from it

Rejected: the guard parsing its limits out of `authoring_pull_requests.md` at
run time. A reworded bullet would silently change or disable a check. A test
that compares the two fails loudly and leaves both readable.

### `the same N` stays in M1 for now

It is on trial by M1's own comment: if it fires on correct bodies, remove it.
Moving it does not change the trial. Its denial gets a line in the Limits
section so the guide stops omitting it.

## Not decided here

- Whether M2 moves in the same release as M1 or later.
- Whether the plugin should add its own guard against committing on `main`,
  for cloud containers that M5 does not reach.
- Fixing `bestdan/tsu`'s PR-description prompt, which contradicts
  `authoring_pull_requests.md`. It belongs in an issue on that repo.
- What Codex's `PreToolUse` accepts. Step 3 under Codex holds until someone
  reads the Codex hook docs and runs one session.

## Graduation

- Decision records: a check on a published artifact denies and has a hatch;
  the guide is checked against the guard; a rule names a check this repo
  ships.
- Conventions: `../conventions.md` `## Hooks` gains the third shape and the
  PR guard; `portable.md` preamble; `authoring_pull_requests.md` `## Limits`.
