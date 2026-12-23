---
created: 2026-12-12
status: accepted
convention: ../conventions.md
---

# Name the kind on screen, and never re-issue a reply for a kind alone

> [!NOTE] 2026-12-23: naming the kind on screen stands; the warning about
> the rest is removed. No hook rides `Stop` any more
> (`2026-12-23-a-reply-goes-out-once.md`).

## Context

`hooks/bare-refs.sh` blocked every reply with a GitHub reference that did not
say whether it was an issue or a PR, so the agent wrote the whole reply again.
It runs on `Stop`, when the reply is already on screen, so the reader read it
twice. That cost is the same one
`2026-12-04-link-references-on-screen-before-blocking.md` removed for links,
and the kind check had kept it. A status reply listing nine issues as
`Ready: #1782, #1793, …` was re-issued in full to add one word per number.

The current hooks reference (code.claude.com/docs/en/hooks, read
2026-12-12) leaves `Stop` no quiet path into the turn: `decision: block` and
`hookSpecificOutput.additionalContext` both continue the conversation, so
the agent answers again either way. Only `MessageDisplay` changes what the
reader sees without a second reply. A probe on 2026-12-12 with Claude Code
2.1.346 in `claude -p` stream-json mode, the mode T3 Code drives, showed the
final `assistant` message carrying the hook's `displayContent`.

The kind of a number is one GraphQL field away:
`repository { issueOrPullRequest(number: N) { __typename } }`, plus
`discussion(number: N)` for a discussion. Many numbers fit one query. An
issue never becomes a PR, so an answer never goes stale.

## Decision

`hooks/link-refs.sh` puts `issue`, `PR` or `discussion` before each GitHub
reference that names no kind, on screen, in the same places
`unkinded` in `hooks/ref_links.py` reads: prose and plain-text fences. It
asks `gh api graphql` once per batch, for every number the cache lacks, with
a 4-second timeout, and caches the answers in TMPDIR for every session on the
machine. `hooks/bare-refs.sh` reads only that cache, never GitHub, so it
judges what the screen could show. A reference whose kind it does not find
gets a `systemMessage` warning to the user, and no block. When the reply is
blocked for a link anyway, the kind sentence joins the reason, so one
re-issue fixes both.

## Consequences

- Good, because a reply naming numbers of the session's repo, or of any
  `owner/repo` that `gh` can read, goes out once with every kind named.
- Good, because a cached number costs no lookup, and a batch with no
  unkinded number makes no call.
- Bad, because the change is display-only: the transcript and the agent's
  context keep the bare number, so the agent is not corrected and keeps
  leaving kinds out.
- Bad, because where `gh` is missing, not signed in, or cannot read the
  repo, nothing names the kind and nothing blocks; the user gets a warning
  line only. A cloud container without `gh` is the common case.
- Bad, because a bare `#NN` beside a named other repo gets no kind, as it
  gets no link, and the link block covers it.
- Bad, because in the terminal a lookup holds the batch back for up to 4
  seconds when the cache misses.
- Bad, because text that leaves the session, a PR body, an issue comment or a
  commit message, was never checked by this hook and still is not.

## Revisit when

- Claude Code lets a hook rewrite the stored message, not only its display.
- Agents are seen leaving kinds out of PR bodies and comments, where nothing
  fixes them: a `PreToolUse` check on `gh pr create`, `gh pr edit`,
  `gh issue comment` and `git commit` bodies would catch that leak, and a
  denied tool call is not a second reply.
- A display surface is found that shows the streamed deltas only.

## Confirmation

`link-refs.test.sh` covers each kind, each place a kind goes and does not, one
call per batch, the cache and a failed lookup, against `scripts/fake_gh.py`.
`bare-refs.test.sh` asserts that a kind alone warns, that a cached kind is
quiet, and that a link block carries the kind sentence.

## Alternatives

- **Remind the agent on `UserPromptSubmit`:** the rule is already injected at
  `SessionStart` and the agent still leaves kinds out, so a reminder lowers the
  miss rate without removing the re-issue.
- **Warn instead of block, with no display fix:** no re-issue, but the reader
  still sees the bare numbers.
- **`Stop` with `additionalContext`:** continues the turn, the same second
  reply as a block.
