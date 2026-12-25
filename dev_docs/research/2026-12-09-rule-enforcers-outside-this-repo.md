---
created: 2026-12-09
question: "which hooks and scripts outside this repo enforce a rule this plugin states, where is each registered, and does it copy the rule text"
feeds: ../designs/2026-12-09-enforcement-beside-its-rule.md
---

# Rule enforcers outside this repo

## Question

Which hooks and scripts in the owner's other repos enforce a rule that this
plugin states, where is each one registered, and does each one copy the rule
text or read it from here?

## Method

Swept on 2026-12-09 on lindev, against this repo at `a1109dc` and
`bestdan/workflow-skills` at `771bf1e4`:

- Every `hooks.json` under `~/src`, worktrees excluded. That found this repo's
  two, the `hooks/hooks.json` of `bestdan/workflow-skills` and of
  `bestdan/papercuts-plugin`, and the Codex hook file of the owner's private
  machine-config repo.
- The private repo's Claude settings, read for every `hooks` entry, and its
  global git hooks.
- `rg` across those repos, excluding `dev_docs/` and changelogs, for the rule
  files' names, `pr-guard`, `400 word`, `empty intensifier`, `Conventional
  Commits` and `[N/A]`.
- `bestdan/tsu` and `bestdan/opx` are not checked out on lindev. Their trees
  were listed through the GitHub API, and tsu's PR and commit generators were
  read in full.

Not swept: `agent-tincan`, `aiutopilot`, and the work repos. None is checked
out here, and none ships a plugin.

The private repo is described rather than named, per
`../decisions/2026-10-15-a-public-repo-names-no-private-repo.md`. Its scripts
carry labels M1 to M10 below. The owner has the mapping from each label to a
path.

## Findings

### The inventory

"Copies" means the script holds its own copy of rule text, a threshold or a
pattern, rather than reading it from this repo.

| ID  | What it is                                            | Rule it enforces here                                                                                                                                                               | Registered                                                                                                               | Copies                                                                  |
| --- | ----------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| M1  | PR title and body guard, denies                       | `authoring_pull_requests.md:16-26`; title grammar `portable.md:105`; narrator voice and intensifiers `writing_about_code.md:151,156`; dangling reference `writing_about_code.md:54` | private repo's Claude settings, `PreToolUse`, `Bash\|mcp__github__create_pull_request\|mcp__github__update_pull_request` | yes: ceiling, phrase regexes, opener list, title regex, override marker |
| M2  | no-op `git add` guard, denies                         | `portable.md:113`                                                                                                                                                                   | Claude settings and Codex hooks, `PreToolUse` `Bash`                                                                     | no; it names `git status` and the reason                                |
| M3  | env-prefixed `git` guard, denies                      | `portable-claude.md:35`                                                                                                                                                             | Claude settings and Codex hooks, `PreToolUse` `Bash`                                                                     | the reason, paraphrased                                                 |
| M4  | sandbox network and `gh api` write guard              | `portable-claude.md:38`, in part                                                                                                                                                    | Claude settings, `PreToolUse` `Bash`                                                                                     | no; it enforces the machine's own `gh` write verbs                      |
| M5  | global git `pre-commit` hook                          | "Never commit to `main`", `portable.md:105`                                                                                                                                         | global `core.hooksPath`, set by the machine's setup                                                                      | no                                                                      |
| M6  | pinned-branch guard                                   | none; enforces a rule in the machine-local instructions                                                                                                                             | Claude settings                                                                                                          | n/a                                                                     |
| M7  | destructive-git guard, asks                           | none; offsets the breadth of the machine's allowlist                                                                                                                                | Claude settings and Codex hooks                                                                                          | n/a                                                                     |
| M8  | `rg -r` flag-trap guard                               | none                                                                                                                                                                                | Claude settings and Codex hooks                                                                                          | n/a                                                                     |
| M9  | generated-settings write guard                        | none; protects a file the machine's sync generates                                                                                                                                  | Claude settings                                                                                                          | n/a                                                                     |
| M10 | `dev_docs/` layout check in the repo's suite          | `dev_docs_layout.md`                                                                                                                                                                | the repo's test runner                                                                                                   | no; it runs `scripts/dev-docs-layout.py` from the installed plugin      |
| W1  | `workflow-skills` `scripts/guard-foreign-worktree.py` | "Stand in the tree you write", `portable.md:111`                                                                                                                                    | `workflow-skills` `hooks/hooks.json`, `PreToolUse` `Bash` and `Edit\|Write\|NotebookEdit`                                | no; it names the rule and cites `portable.md`                           |
| W2  | `workflow-skills` `scripts/guard-pinned-branch.py`    | none; same rule as M6                                                                                                                                                               | `workflow-skills` `hooks/hooks.json`                                                                                     | n/a                                                                     |
| W3  | `workflow-skills` `scripts/merge-tier.py`             | none; it reads a title's Conventional Commits type to pick a merge tier                                                                                                             | called by the landing flow                                                                                               | its own title regex                                                     |
| W4  | `workflow-skills` `scripts/coreview-conventions.sh`   | none; it delivers `writing_about_code.md` and `reviewing.md` to reviewers                                                                                                           | co-review's dispatcher                                                                                                   | no; it prints the installed plugin's paths                              |

`bestdan/papercuts-plugin` registers five hooks. All of them capture or flush
friction records, and none enforces a rule. `bestdan/opx` ships skills and no
hooks.

### M1 has drifted from the guide it enforces

Checked against `authoring_pull_requests.md` at `a1109dc`:

- **Openers.** M1 denies eight openers: "this pr", "this pull request", "this
  change", "this commit", "this patch", "in this pr", "in this change",
  "continuing the series". `authoring_pull_requests.md:20` names only "This PR".
- **A denial the Limits list omits.** M1 denies any `the same <number> <word>`.
  The Limits list at `authoring_pull_requests.md:14-22` does not mention it.
  The rule it comes from, `writing_about_code.md:54`, is a judgment about
  whether an antecedent is present. M1's own comment says the regex also
  denies correct prose, and that the pattern is copied from
  `scripts/insider_prose.py:54` here.
- **Counts.** M1 also denies counts of classes and functions. The guide says
  "lines or files".
- **The override marker.** M1 waives every rule, the title rules included,
  when `<!-- pr-guard: allow -->` sits on a line of its own in the body. A
  title-only `gh pr edit` carries no body, so it gets no waiver.
  `authoring_pull_requests.md:24` says only "where a check offers one", and
  cannot name the marker or the own-line condition.
- **Codex.** M1 is not in the private repo's Codex hook file. That repo's own
  context-split doc records the omission and says nothing decided it.

### This repo has done this once before

A decision record in the private repo, dated 2026-09-15, concluded that a
guard for backticks in a `gh` body belonged here rather than there, so that it
would reach every reader of the rule. That became #39 and `hooks/gh-body-guard.sh`.
`portable.md:120` now names the hook, which is the precedent for a rule here
naming a check this repo ships.

### Codex has a `PreToolUse` gate

The private repo's Codex hook file registers M2, M3, M7 and M8 on `PreToolUse`
with matcher `Bash`. M2 and M3 run unchanged there. M7 takes a
`--decision block` argument, which makes it print Codex's `block` decision
instead of Claude Code's `ask`. This repo's `codex/hooks.json` registers
`SessionStart` only, and `README.md:81-87` says that hook is not yet verified
on a live Codex session.

Not checked: the Codex hook documentation, so whether Codex's `PreToolUse`
sees MCP tool calls, and whether it honours `permissionDecision: deny` or only
`decision: block`. That M2 and M3 run unmodified there suggests the first form
works; it was not tested.

### Adjacent drift that is not enforcement

- `bestdan/tsu` `src/commands/git/utils/claude/generate-pr-description.ts`
  prompts a model for `## Summary`, `## Changes` and `## Testing` sections,
  with notes on "what was tested". That contradicts the shape in
  `authoring_pull_requests.md` and its ban on test-status claims. It generates
  a body and checks nothing.
- W3's title regex differs from M1's: W3 requires exactly one space after the
  colon and allows an empty scope; M1 allows any number of spaces and rejects
  an empty scope.

## Feeds

`../designs/2026-12-09-enforcement-beside-its-rule.md`.
