---
created: 2026-12-23
status: accepted
supersedes: 2026-10-03-list-label-check-blocks-like-the-handoff-check.md
convention: ../conventions.md
---

# List numbers are relabelled on screen, and a `Stop` block asks for the whole reply

## Context

`hooks/list-labels.sh` blocked on `Stop` when a list number named two items, and
asked for a short correction below the reply. The owner rejected that form on
sight: a footnote of new labels makes the reader match each one back to a reply
further up. They asked for the reply to be printed again whole under a clear
header, or for the repeat to be prevented.

Relabelling on screen, as links are fixed, was turned down earlier because the
agent would not know the labels the user answers by
(`2026-12-23-a-stop-hook-asks-for-a-correction-not-a-second-reply.md`,
Alternatives). A `UserPromptSubmit` hook can tell it.

## Decision

- `hooks/link-refs.sh` relabels as the reply streams, through
  `hooks/list_labels.py`. The first numbered list keeps its numbers. A later list
  that would repeat one shows `B1`, `B2`. A numbered list inside item 3 shows
  `3a`, `3b`. A letter the reply already uses for its own labels is skipped.
- `hooks/label-context.sh` runs on `UserPromptSubmit` and adds the labels shown in
  the last turn, from its last message that had any, to the user's message, each
  with the item's opening words.
- `hooks/list-labels.sh` is removed from `Stop`.
- The two checks left on `Stop`, for commands and pasted handoffs, have no fix on
  screen. `correction()` asks for the whole reply again, under the heading
  `⚠️ Corrected reply (replaces the one above)`.

## Consequences

- Good, because a repeated number no longer adds a second message.
- Good, because after a `Stop` block the last message can be read alone.
- Bad, because a blocked command or handoff makes the reply appear twice. The
  heading marks where the second starts.
- Bad, because prose is not relabelled. "Approve step 2" keeps its number when the
  step it means shows as `B2`. Of the 13 replies the old check flagged (see
  Confirmation), 3 name an item by number in prose.
- Bad, because the letter says nothing about the list's kind, as `Q1` would.
- Bad, because a label can still repeat when the reply first uses a letter itself
  after the screen has shown it, when it writes its own `1a` beside a generated
  one, or when a number stands where the hook does not read it as a list number: in
  a blockquote, in a heading (`### 1.`), or after a bullet (`- **1.**`).
- Bad, because an app that ignores `MessageDisplay` shows the repeated numbers, and
  the agent is still told about labels the user did not see.

## Revisit when

- Claude Code lets a hook hold a reply, or rewrite the stored message, before it
  is shown.

## Confirmation

`list-labels.test.sh` covers the labels, the display hook across batches and the
context hook. Of 3,355 distinct assistant messages in one machine's transcripts
on 2026-12-23, the old check flags 13, and relabelled, no two items at any level
of those 13 share a label.

## Alternatives

- **`PreToolUse`:** it fires on tool calls, and a reply is not one.
- **Keep the block and reprint the reply:** always two copies, for a fault the
  screen can fix.
- **Rely on the `portable.md` bullet:** it was in context for replies that broke it.
