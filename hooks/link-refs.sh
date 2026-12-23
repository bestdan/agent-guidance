#!/usr/bin/env bash
# MessageDisplay hook. Links each PR, issue or ticket reference in a reply on
# screen, as the reply is shown, and relabels a list number that names two items. `portable.md`: "In a reply to me, make every
# reference I may open a link I can click."
#
# What it links, in link-refs.py beside this file, through ref_links.py:
# `owner/repo#NN`, unless the repo part ends in a file extension such as `.md`,
# which makes it a path; a bare `#NN`, as below; and a tracker key such as
# `ABC-142`, when AGENT_GUIDANCE_TRACKER_URLS names a URL for its prefix. That
# variable is machine-local configuration, `PREFIX=URL` entries with `{key}` in
# the URL, because a tracker host is private and this repo is public. It skips
# code, fenced blocks, blockquotes, links and URLs.
#
# Which repo a bare `#NN` is in, the first that applies:
#   the one the message names with that number, as `owner/repo#NN` or by URL;
#   the session's GitHub `origin`, when the message names no other repo;
#   `origin`, when GitHub says it has that number.
# Otherwise it stays bare. The first and the last can be wrong, for a number that
# both repos have and the message means the other one by.
#
# It also puts the kind, `issue`, `PR` or `discussion`, in front of each GitHub
# reference that names none, for the `portable.md` bullet "Name the kind of
# every GitHub reference". One `gh` GraphQL call per batch finds the kinds,
# with a 4-second timeout, and a cache in TMPDIR keeps them across sessions,
# since an issue never becomes a PR. It reads plain-text fences for this, but
# links nothing there. With no `gh`, or no answer, the reference is shown as it
# was.
#
# It relabels list numbers through list_labels.py, for the `portable.md` bullet
# "Give each list label in a reply one meaning": a second list that repeats a
# number shows `B1`, and a numbered list inside a numbered item shows `3a`. Code
# and blockquotes are left as written. The labels are saved, and
# hooks/label-context.sh gives them to the agent with the user's next message.
#
# Why a display hook. Only Stop sees the finished reply, and by then it is on
# screen, so a Stop hook could only ask for a second message. This
# runs while the reply streams and replaces the text shown. The change is
# display-only: the transcript, and what the agent reads back, keep the text as
# written.
#
# A batch is whole lines, except the last batch of a message, which may end
# mid-line. What an earlier batch opened or named is kept per message in a
# small per-session state file.
#
# Exit 0 on every path, and say nothing when anything fails: Claude Code then
# shows the original text.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
payload="$(cat)"

PAYLOAD="$payload" python3 "$here/link-refs.py" 2>/dev/null

exit 0
