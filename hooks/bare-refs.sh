#!/usr/bin/env bash
# Stop hook. Reports a PR, issue or ticket reference the reply left bare.
# `portable.md`: "In a reply to me, make every reference I may open a link I
# can click." It also reports a GitHub reference with no kind word before it,
# for the `portable.md` bullet "Name the kind of every GitHub reference": issues
# and PRs share one number sequence. `unkinded` in ref_links.py decides what
# counts, and reads plain-text fences too, where diagrams live. link-refs.sh
# puts the kind on screen for each number it can look up, so a missing kind
# alone never blocks here: it only warns the user about the numbers whose kind
# no lookup found, and its reason rides along when a link blocks anyway.
#
# What it catches, in bare-refs.py beside this file: `#543` and
# `owner/repo#543` with two digits or more, and a tracker key such as `ABC-142`
# (tracker_keys.py decides what counts as one), anywhere in the reply's prose,
# tables and lists included. It skips what is already a link or is not prose to
# open: markdown links, URLs, code spans, fenced blocks, blockquotes. So
# anything that only looks like a reference, a hex colour such as #123456
# included, is exempt once it is written in code ticks. The same goes for the
# shapes it still reads as prose and blocks on: a two-segment path with a
# file extension and a numeric anchor (`docs/a.md#12`, which ref_links.py will
# not link as `owner/repo#12`; one with no listed extension is linked as a
# repo instead), an indented code
# block, a lazy blockquote continuation line with no `>`, a code span wrapped
# across a line break, and a shortcut reference link `[#42]`.
#
# What it does not catch: a reference spelled out in words, "PR 543" or "issue
# 12", which reads the same as any other number; a single-digit `#5`, which is
# a rank as often as an issue; a commit hash, which has no shape a script can
# tell from any other hex; and a local path, which the same bullet also covers.
# The portable.md bullet still carries those.
#
# Why Stop, and why it blocks once: the same reasons as copyable-command.sh,
# whose header gives them. The references live in the reply text, which only
# Stop sees, after the reply is on screen. `decision: block` is the one output
# that reaches the agent, and on the forced turn `stop_hook_active` is true, so
# a reply that still has a reference it cannot link cannot loop.
#
# Exit 0 on every path, including a payload or transcript this cannot read.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
payload="$(cat)"

case "$payload" in
  *'"stop_hook_active":true'* | *'"stop_hook_active": true'*) exit 0 ;;
esac

PAYLOAD="$payload" python3 "$here/bare-refs.py" 2>/dev/null

exit 0
