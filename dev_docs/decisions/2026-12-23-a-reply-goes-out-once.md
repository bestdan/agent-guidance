---
created: 2026-12-23
status: accepted
supersedes: 2026-12-23-a-stop-hook-asks-for-a-correction-not-a-second-reply.md
convention: ../conventions.md
---

# A reply goes out once, so no hook rides `Stop`

## Context

Four hooks blocked on `Stop` for a fault in the reply's text: a repeated list
number, an unlinked reference, a command that would not survive a copy, and a
pasted handoff. `Stop` fires when the reply is on screen, so each block added a
second message. A short correction under a heading replaced the full rewrite the
same day, and the owner rejected it on its first real use: a long reply followed
by a footnote about it is still two replies.

That reply was blocked over a reference the screen could have linked. It linked an
issue of another repo, so `hooks/link-refs.sh` held back every bare `#27` as
possibly that repo's. The reply had already linked `#27` to its own repo.

## Decision

No hook rides `Stop`. The four hooks and `hooks/stop_turn.py` are removed.
Their rules stay in `portable.md`, which the agent reads at session start.

`hooks/link-refs.sh` resolves a bare `#NN` beside another repo's name. It takes
the repo the message names with that number, as `owner/repo#NN` or by URL. With
none, it takes `origin` when the kind lookup says `origin` has the number.
Otherwise the reference is shown bare, and so it is when the lookup fails.

## Consequences

- Good, because the reader gets one message, linked as it is shown.
- Good, because a `claude -p` caller's `result` is always the answer itself.
- Bad, because nothing catches a repeated list number, a wrapped command or a
  pasted handoff. The reader asks when a label is ambiguous.
- Bad, because a bare `#NN` meant for another repo links to `origin` when `origin`
  has that number too and the message never ties the number to its repo.
- Bad, because a reference first tied to its repo in a later batch was already
  shown, linked or bare, by the time the link arrives.

## Revisit when

- Claude Code lets a hook hold a reply, or rewrite the stored message, before it
  is shown.

## Confirmation

`link-refs.test.sh` covers a `#NN` beside another repo: known to `origin`, linked
earlier in the message, given to the other repo, and given to both.

## Alternatives

- **Keep a short correction for the command check alone:** a wrapped command can
  half-run, the worst of the four faults. It is still a second message, and it
  arrives after the command can be copied.
- **Relabel lists on screen:** the agent's context keeps the old labels, so an
  answer of "Q2" would name a label the agent never wrote.
