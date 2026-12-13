#!/usr/bin/env bash
# MessageDisplay hook. Links each PR, issue or ticket reference in a reply on
# screen, as the reply is shown. `portable.md`: "In a reply to me, make every
# reference I may open a link I can click."
#
# What it links, in link-refs.py beside this file, through ref_links.py, which
# bare-refs.sh shares: `owner/repo#NN`, unless the repo part ends in a file
# extension such as `.md`, which makes it a path; a bare `#NN` to the repo of the
# session's `origin` remote, when that is on GitHub and the message names
# no other repo; and a tracker key such as `ABC-142`, when
# AGENT_GUIDANCE_TRACKER_URLS names a URL for its prefix. That variable is
# machine-local configuration, `PREFIX=URL` entries with `{key}` in the URL,
# because a tracker host is private and this repo is public. It skips what
# bare-refs.sh skips: code, fenced blocks, blockquotes, links and URLs.
#
# It also puts the kind, `issue`, `PR` or `discussion`, in front of each GitHub
# reference that names none, for the `portable.md` bullet "Name the kind of
# every GitHub reference". One `gh` GraphQL call per batch finds the kinds,
# with a 4-second timeout, and a cache in TMPDIR keeps them across sessions,
# since an issue never becomes a PR. It reads plain-text fences for this, as
# bare-refs.sh does, but links nothing there. With no `gh`, or no answer, the
# reference is shown as it was, and bare-refs.sh warns about it.
#
# Why a display hook, and what it does not do. Only Stop sees the finished
# reply, and by then it is on screen, so bare-refs.sh could only block and have
# the agent write the whole reply again. This runs while the reply streams and
# replaces the text shown, so the reference reaches the reader linked the
# first time. The change is display-only: the transcript, and what the agent
# reads back, keep the bare text. bare-refs.sh resolves the same way and blocks
# on every reference this left bare in the turn's last message, the only one it
# reads. It can also block on one this linked, when
# a repo named later in the message makes that link possibly the wrong repo.
#
# A batch is whole lines, except the last batch of a message, which may end
# mid-line. A fenced block or a named repo can come in an earlier batch, so
# link-refs.py keeps both per message in a small per-session state file.
#
# Exit 0 on every path, and say nothing when anything fails: Claude Code then
# shows the original text.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
payload="$(cat)"

PAYLOAD="$payload" python3 "$here/link-refs.py" 2>/dev/null

exit 0
