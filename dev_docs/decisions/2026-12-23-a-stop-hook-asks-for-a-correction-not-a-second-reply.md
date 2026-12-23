---
created: 2026-12-23
status: accepted
convention: ../conventions.md
---

# A Stop hook asks for a marked correction, not a second copy of the reply

> [!NOTE] 2026-12-23: the link check, `bare-refs`, is removed. The other three
> checks keep the correction described here (`2026-12-23-links-are-fixed-on-screen-only.md`).

> [!NOTE] 2026-12-23: the short correction is replaced by the whole reply under a
> heading, and list numbers are fixed on screen
> (`2026-12-23-list-numbers-are-relabelled-on-screen.md`). The separate wording for
> scripted runs stands.

## Context

Four hooks block on `Stop`, when the reply is already on screen.
`hooks/list-labels.sh` and `hooks/bare-refs.sh` told the agent to re-issue the
reply, so it wrote the whole reply again. The two copies run together: in T3
Code only a small grey "Stop hook asked Claude to continue" line separates
them, and a reader scrolling a long reply does not see where the second starts.

A scan of one machine's transcripts for the 30 days to 2026-12-23 compared each
blocked reply with the message that followed it:

| What the reason asked for                      | Blocks | Median length of follow-up / reply | Follow-ups at 0.8 or more |
| ---------------------------------------------- | ------ | ---------------------------------- | ------------------------- |
| re-issue the reply (`list-labels`)             | 8      | 1.03                               | 8                         |
| re-issue the reply (`bare-refs`, missing link) | 14     | 1.12                               | 14                        |
| re-issue the reply (`bare-refs`, missing kind) | 3      | 1.07                               | 3                         |
| re-issue each command (`copyable-command`)     | 7      | 0.25                               | 0                         |

The agent does what the reason asks, so the wording decides whether there is a
duplicate.

## Decision

Every blocking `Stop` hook ends its reason with `correction()` from
`hooks/stop_turn.py`. It says the reply stays on screen, forbids repeating it,
and asks for a rule and the heading `⚠️ Correction to the reply above`, then
only the corrected items. The label check asks for each relabelled item as its
new label and a few words; the link check asks for a list of links.

A scripted `claude -p` run is the exception. Its `result` is the last message
alone, so a correction would replace the answer. `correction()` asks for the
whole corrected reply when `CLAUDE_CODE_ENTRYPOINT` is `sdk-cli`. T3 Code drives
the same mode for a person and sets `t3-code`, so it gets the short form
(both values read from a `Stop` hook on 2026-12-23, Claude Code 2.1.346).

## Consequences

- Good, because the reader reads the reply once, and sees where the correction
  starts.
- Good, because two hooks blocking one reply ask for one heading.
- Bad, because the reply above keeps its ambiguous labels or bare references,
  so the reader matches a correction to its item.
- Bad, because `claude -p` keeps an entrypoint it inherits: a script started
  from inside a T3 Code thread is taken for a person, and its `result` holds the
  correction alone. Unsetting `CLAUDE_CODE_ENTRYPOINT` for that call avoids it.
- Bad, because the heading depends on the agent following the reason; no hook
  checks it on the forced turn.

## Revisit when

- Claude Code lets a hook replace a reply already on screen, or hold it until
  `Stop` hooks pass.

## Confirmation

Each hook's suite asserts that its block reason carries `CORRECTION`, and
`list-labels.test.sh` that the entrypoint picks the form.

## Alternatives

- **Relabel on screen through `MessageDisplay`, as links are:** the display
  changes but the agent's context does not, so an answer of "Q2" would name a
  label the agent never wrote.
- **Keep the full re-issue and add a heading:** marks the restart but still
  makes the reader read everything twice.
- **Warn the user and do not block:** no second message, but the labels stay
  ambiguous and nobody assigns new ones.
