---
created: 2026-12-04
status: accepted
convention: ../conventions.md
---

# Link references on screen, and block only on the ones that cannot be linked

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
of the session's cwd, when the turn so far names no other repo; and a tracker
key whose prefix `AGENT_GUIDANCE_TRACKER_URLS` maps to a URL. The tracker map
comes from the environment because a tracker host is private and this repo is
public.

`hooks/bare-refs.sh` now blocks only on the references `link-refs.sh` could not
link. Both decide through `hooks/ref_links.py`.

## Consequences

- Good, because a reply with resolvable references goes out once, linked.
- Bad, because the transcript and the agent's own context keep the bare text,
  so the agent is not corrected and keeps writing references bare.
- Bad, because a display surface that renders the streamed deltas, not the
  final message, shows the references bare and nothing blocks.
- Bad, because a bare all-digit hex colour is linked as an issue rather than
  blocked. Code ticks still exempt it.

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
