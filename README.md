# agent-guidance

Portable agent preferences, injected at the start of every coding-agent session.
They reach every repo, every machine, and cloud sessions where the agent's home
directory is not yours.

This repo is the source of truth for the rules. `portable.md` holds every rule
that any harness can act on. `portable-claude.md` holds the rules that name
Claude Code machinery.

Each of the two files declares a `GUIDANCE-SENTINEL-*` marker. A session that
carries no marker shows that delivery is broken.

## What it ships

| File                         | Reaches                                       | Carries                                                                                                                                                                                                         |
| ---------------------------- | --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `portable.md`                | every harness                                 | preferences any coding agent can act on                                                                                                                                                                         |
| `portable-claude.md`         | Claude Code only                              | preferences that name Claude Code machinery                                                                                                                                                                     |
| `inject.sh`                  | Claude Code and Codex `SessionStart`          | prints the hook's JSON contract for the files it is given; both by default                                                                                                                                      |
| `codex/hooks.json`           | Codex CLI                                     | registers `inject.sh` with `portable.md` only                                                                                                                                                                   |
| `skills/plugin-delivery`     | Claude Code, on demand                        | why a release may not have reached the session reading it, and what to do                                                                                                                                       |
| `skills/authoring`           | Claude Code, at PR time                       | reads `writing_about_code.md` and `authoring_pull_requests.md`                                                                                                                                                  |
| `skills/reviewing`           | Claude Code, when reviewing a change          | reads `writing_about_code.md` and `reviewing.md`                                                                                                                                                                |
| `skills/testing`             | Claude Code, when writing or reviewing a test | reads `testing.md`                                                                                                                                                                                              |
| `skills/consult`             | Claude Code, before asking the user           | briefs a fresh, blind consultant at the same model tier or higher                                                                                                                                               |
| `skills/handoff`             | Claude Code, when a handoff is asked for      | writes the note outside every checkout and replies with a one-line pointer                                                                                                                                      |
| `agents/consultant.md`       | Claude Code, dispatched by `consult`          | read-only; returns a verdict, a calibrated confidence and the crux                                                                                                                                              |
| `hooks/dev-docs-context.sh`  | Claude Code, before a `dev_docs/` write       | names `dev_docs_layout.md` and the directory's `README.md`, once a session                                                                                                                                      |
| `hooks/gh-body-guard.sh`     | Claude Code, before every Bash call           | denies a free-text `gh` argument the shell would run a substitution inside                                                                                                                                      |
| `hooks/prose-context.sh`     | Claude Code, before a write or edit           | a tracker key in an added comment; insider prose on a markdown write                                                                                                                                            |
| `hooks/copyable-command.sh`  | Claude Code, when a reply ends                | a `! <command>` too long, or too many lines, to survive a copy                                                                                                                                                  |
| `hooks/label-context.sh`     | Claude Code, when the user sends a message    | the list labels the last reply showed on screen, when they differ from the numbers the agent wrote                                                                                                              |
| `hooks/link-refs.sh`         | Claude Code, while a reply is shown           | links each reference it can resolve, names the kind of each GitHub reference `gh` can look up, and relabels a list number that names two items, on screen only; tracker keys need `AGENT_GUIDANCE_TRACKER_URLS` |
| `hooks/handoff-inline.sh`    | Claude Code, when a reply ends                | a handoff pasted into the reply as a long quote or code block                                                                                                                                                   |
| `dev_docs_layout.md`         | every harness, by name                        | how a repo's `dev_docs/` is laid out: directories, naming, front matter                                                                                                                                         |
| `testing.md`                 | every harness, by name                        | what makes a test worth writing, and when deleting one is the right change                                                                                                                                      |
| `build_the_machine.md`       | every harness, by name                        | when a model belongs on a workflow's runtime path, and keeping agents swappable                                                                                                                                 |
| `scripts/dev-docs-layout.py` | any repo's check suite                        | checks a repo's `dev_docs/` against that layout, exiting 1 on a violation; `--write-index` regenerates the indexes                                                                                              |
| `actions/dev-docs`           | any repo's CI, as `@main`                     | exports `AGENT_GUIDANCE_DIR` and runs that checker, so CI needs no plugin install                                                                                                                               |

The plugin is the repository root. `hooks/hooks.json` registers each hook on the
event that can see its trigger:

- `SessionStart` runs `inject.sh`.

- `PreToolUse` runs the hooks that act before a call, across two matchers.
  `Write|Edit` carries the `dev_docs/` pointer and the prose checks, and `Bash`
  carries the `gh` guard.

- `Stop` runs the hooks that read a finished reply, because no other event sees
  one.

- `MessageDisplay` runs the linker, which changes a reply as it is shown.

- `UserPromptSubmit` runs the hook that tells the agent which list labels were
  shown.

Each hook is a shell wrapper beside a `.py` file that holds its program. The
root `plugin.json` follows the [Agent Plugins](https://agent-plugins.org) layout
for harnesses that read it.

Guidance takes one of three routes, chosen by when it is needed:

- Preferences have to be in context from the first turn, so they ride the
  always-on hook.

- Troubleshooting is noise until a symptom appears, so it is a skill that the
  harness loads when the symptom shows up.

- Guidance needed at one mechanical moment rides a `PreToolUse` hook, which the
  harness fires on the event rather than offering to the model.
  `hooks/dev-docs-context.sh` names the `dev_docs/` layout before the first
  write under that directory.
  `dev_docs/research/2026-09-16-paths-frontmatter-on-plugin-skills.md` records
  why a skill's `paths:` front matter cannot do this.

The cost of three routes is that the payload, the skills and the hooks can skew,
as [Versioning](#versioning) explains.

## Install

Claude Code:

```
claude plugin marketplace add bestdan/agent-guidance
claude plugin install agent-guidance@agent-guidance
```

Cloud sessions install enabled plugins from account settings, so enable
`agent-guidance@agent-guidance` there as well. No local file can do that for you.

Codex CLI reads the root `plugin.json`, whose `extensions.com.openai.hooks`
points at `codex/hooks.json`. That registers the same `inject.sh` on Codex's
`SessionStart`, whose output contract matches Claude Code's, and hands it
`portable.md` alone, so Codex never sees `portable-claude.md`. The hook is
declared but not yet verified on a live Codex session. Until it is, the author's
machine-local sync also builds `~/.codex/AGENTS.md` from `portable.md` at shell
startup. Codex gets the guidance either way.

```
codex plugin marketplace add bestdan/agent-guidance
```

## Why a hook and not a CLAUDE.md

A plugin's `SessionStart` hook is the one channel that reaches a cloud session
on the first turn. A harness reads user preferences from its own home directory,
and a cloud container's home is not yours. The comment block in `inject.sh`
carries the full reasoning.

## Versioning

Neither manifest declares a version, on purpose. The resolved version is the
commit, so every push is an update and nothing depends on remembering to bump
a string. `inject-selftest.test.sh` fails if one comes back.

**Every push is an update, but no session picks up a new _payload_ on its own.**
A local machine sits on the old commit until `claude plugin marketplace update`
and `claude plugin update` run. A cloud environment is frozen at its last build:
a cached setup script is skipped entirely, and nothing inside a session can move
it. Both failures are silent. The payload cannot advance by itself. A skill can,
which causes the skew described at the end of this section.

So the hook appends a **provenance block** that names the copy it loaded, the
date its payload was written, and how to refresh it. An installed copy is named
by its commit, and a `--plugin-dir` copy as "a working checkout". The block does
not make a session current. It lets a session say what it is running. The hook
computes the block at inject time, because a literal in the markdown reads the
same on a fresh copy and a year-old one.

The block also names the **plugin root** it delivered from. The `Rules` bullets
in `portable.md` send a harness with no skills to that directory for files such
as `writing_about_code.md` and `dev_docs_layout.md`. `dev_docs/conventions.md`
says which carriers resolve the root and which do not.

A local Claude session has a second route: `claude plugin list` reports
`Version: <commit>` (verified 2026-09-10). There, the block saves running a
command and knowing that one is needed. On **Codex** the block is the only
route, because its generated `~/.codex/AGENTS.md` reads identically however old
it is.

**The payload and the skill can skew, and neither one dates the other.**
Auto-update hot-loads newer skills into a running process, but leaves the
registry and the bundled hooks pinned to the old install ([issue #52218](https://github.com/anthropics/claude-code/issues/52218)). A session can
therefore be reading a current `skills/plugin-delivery` while running a stale
`portable.md`, or the reverse. The provenance block dates only the payload. Do
not infer the payload's age from anything the skill says.

`skills/plugin-delivery` says why a release stalls. It also carries the upstream
reports, the fixes that do not work, and the cloud procedure.

## Tests

```
scripts/run-tests.sh
```

`inject.test.sh` proves the wiring, and `inject-selftest.test.sh` proves that
each of those assertions fails when its wiring is broken. `skills.test.sh` does
the same job for `skills/`. A skill whose front matter does not parse is skipped
rather than reported, so it is never offered. `skills-selftest.test.sh` mutates
the skills and fails if `skills.test.sh` still passes, because an assertion that
cannot fail looks the same as one that holds.

`prose-check.test.sh` checks content, not wiring. It runs
`scripts/prose-check.py` over every tracked markdown file and fails on a
paragraph with more than one em-dash interruption, a rule from
`writing_about_code.md`. The same script reports how many sentences run over the
25-word cap, and that half never fails. Why the two rules are treated
differently is in `dev_docs/conventions.md`.

`dev-docs-layout.test.sh` checks content too. It pins each rule of
`scripts/dev-docs-layout.py` at its boundary on fixtures, then runs the checker
over this repo's own `dev_docs/`. A file that breaks `dev_docs_layout.md`
therefore fails CI here, as it does in any repo that runs the checker.
