---
created: 2026-12-23
status: accepted
convention: ../conventions.md
---

# References are fixed on screen only, and no `Stop` hook checks them

> [!NOTE] 2026-12-23: list numbers are now fixed on screen too (`2026-12-23-list-numbers-are-relabelled-on-screen.md`).

## Context

`hooks/bare-refs.sh` blocked on `Stop` when a reply left a reference unlinked.
`Stop` fires when the reply is on screen, so each block added a second message. A
short correction under a heading replaced the full rewrite the same day, and the
owner rejected it on its first real use: a long reply with a footnote about its
links.

That reply was blocked over a reference the screen could have linked. It linked an
issue of another repo, so `hooks/link-refs.sh` held back every bare `#27` as
possibly that repo's. The reply had already linked `#27` to its own repo.

## Decision

`hooks/bare-refs.sh` is removed. The checks for list numbers, commands and pasted
handoffs stay on `Stop`: each reports a fault that makes a reply unsafe to answer
or to copy, and the screen has no fix for it.

`hooks/link-refs.sh` resolves a bare `#NN` beside another repo's name. It takes
the repo the message names with that number, as `owner/repo#NN` or by URL. With
none, it takes `origin` when the kind lookup says `origin` has the number.
Otherwise the reference is shown bare, and so it is when the lookup fails.

## Consequences

- Good, because a missing link no longer adds a second message.
- Bad, because a reference the screen cannot resolve stays bare and nothing
  reports it.
- Bad, because a bare `#NN` meant for another repo links to `origin` when `origin`
  has that number too and the message never ties the number to its repo.
- Bad, because the reverse also happens: in "`#42` ports `o/x#42`" the bare number
  links to `o/x`. A repo named only in code or a quote counts the same way, which
  is right for a real command about that repo and wrong for an example.
- Bad, because a failed lookup is not retried within the message, so its number
  stays bare there. A retry could hold up every batch by 4 seconds.
- Bad, because a reference first tied to its repo in a later batch was already
  shown, linked or bare, by the time the link arrives.

## Revisit when

- Claude Code lets a hook hold a reply, or rewrite the stored message, before it
  is shown.

## Confirmation

`link-refs.test.sh` covers a `#NN` beside another repo: known to `origin`, linked
earlier in the message, given to the other repo, and given to both.

## Alternatives

- **Remove all four `Stop` checks:** no reply is ever followed by a correction, but
  a repeated number, a command that half-runs and a mangled handoff go
  unreported. The owner turned this down.
- **Keep a short correction for links:** still a second message, for a fault that
  costs the reader one lookup.
