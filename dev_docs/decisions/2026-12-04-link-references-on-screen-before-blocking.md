---
created: 2026-12-04
status: accepted
convention: ../conventions.md
---

# Link references on screen, and block only on the ones that cannot be linked

> [!NOTE] 2026-12-23: linking on screen stands; the block on what it
> could not link is removed, and a `#NN` beside another repo is now linked when
> its repo can be told. No hook rides `Stop` any more
> (`2026-12-23-a-reply-goes-out-once.md`).

## Context

`hooks/bare-refs.sh` blocked every reply that left a `#NN`, an `owner/repo#NN`
or a tracker key unlinked, so the agent re-issued it. Only `Stop` sees the
finished reply, and by then it is on screen. In practice almost every reply
that named a PR or a ticket went out twice, and the reader read it twice.

Claude Code's `MessageDisplay` event runs while a reply streams and can
replace the text shown with `displayContent`. It cannot block or reach the
agent, and the transcript keeps the original text. A probe on 2026-12-04
showed that in `claude -p` stream-json mode the streamed deltas carry the raw
text and the final `assistant` message carries the replacement. The user
confirmed that T3 Code shows the replacement in a thread.

## Decision

Register `hooks/link-refs.sh` on `MessageDisplay`. It links what it can
resolve without a guess: `owner/repo#NN`; a bare `#NN` to the GitHub `origin`
of the session's cwd, when the message names no other repo; and a tracker
key whose prefix `AGENT_GUIDANCE_TRACKER_URLS` maps to a URL. The tracker map
comes from the environment because a tracker host is private and this repo is
public.

`hooks/bare-refs.sh` now blocks only on the references it cannot resolve from
the whole final message: those `link-refs.sh` left bare, and a bare `#NN` it
linked before a later batch of the same message named another repo. A batch,
once shown, cannot be re-rendered, so that link may point at the wrong repo.
Both decide through `hooks/ref_links.py`, and both judge one message:
`bare-refs.sh` reads `last_assistant_message`, the turn's final message, so
`link-refs.sh` keeps its "another repo was named" state per message, not per
turn. Judged per turn, a repo named in an earlier message would leave a final
`#NN` bare on screen while `bare-refs.sh` resolved it and stayed quiet.

`MessageDisplay` arrived in Claude Code 2.1.152. Since 2.1.101 an unrecognised
hook event name in `settings.json` no longer makes Claude Code ignore the whole
file. The changelog says nothing about a plugin's `hooks/hooks.json`, so
whether an older CLI keeps this plugin's other hooks is unverified. Both
versions are in the
[Claude Code changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md).

## Consequences

- Good, because a reply with resolvable references goes out once, linked.
- Bad, because the transcript and the agent's own context keep the bare text,
  so the agent is not corrected and keeps writing references bare.
- Bad, because a display surface that renders the streamed deltas, not the
  final message, shows the references bare and nothing blocks.
- Bad, because on a Claude Code older than 2.1.152 nothing links a resolvable
  reference and nothing blocks on it.
- Bad, because a bare all-digit hex colour is linked as an issue rather than
  blocked. Code ticks still exempt it.
- Bad, because a repo whose name ends in a listed file extension
  (`acmesh-official/acme.sh#12`) is read as a path: it is never linked, so
  `bare-refs.sh` blocks until the agent links it. Such a name also does not
  count as another repo, so a bare `#NN` beside it links to `origin`.
- Bad, because a two-segment path with a numeric anchor and no listed
  extension (`docs/guide#12`) is linked as a repo rather than blocked on.
  GitHub line anchors are `#L12`, which is not matched, so the shape is rare.
- Bad, because a bare `#NN` linked in an early batch is blocked on when a
  later batch names another repo, so that reply still goes out twice.

## Revisit when

- A display surface turns out to show the streamed deltas only.
- Claude Code lets a hook rewrite the stored message, not only its display.

## Confirmation

`link-refs.test.sh` covers each shape, the cases left alone, a fence across
batches and the registration. `bare-refs.test.sh` asserts that a resolvable
reference no longer blocks and an unresolvable one still does.

## Alternatives

- **Inject the URL patterns on `UserPromptSubmit`:** makes linking cheap for
  the agent but still relies on it, so the block stays as frequent as the
  agent's misses.
- **Keep blocking on everything:** the cost this record exists to remove.
