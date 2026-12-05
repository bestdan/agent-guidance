#!/usr/bin/env python3
"""Reports a PR, issue or ticket reference left bare in a reply. Run by
hooks/bare-refs.sh.

Reads the Stop payload from PAYLOAD, finds the text of the turn that just
ended, and writes the hook response on stdout or nothing at all. The wrapper
carries the reasoning; this is the program it runs.
"""

import json
import os
import re
import sys

from stop_turn import turn_text
from tracker_keys import tracker_keys

FENCE = re.compile(r"(`{3,}|~{3,})")
QUOTE = re.compile(r"^\s*>")

# Spans that are already a link, or are code. Removed before the scan, in this
# order: a code span can hold brackets, and a link's text can hold a `#543`.
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
# `[text](url)` and `[text][label]`, with one level of nested brackets in the
# text so `[PR #5 [draft]](url)` still counts as one link.
INLINE_LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\](?:\([^)\s]*(?:\s[^)]*)?\)|\[[^\]]*\])")
AUTOLINK = re.compile(r"<[a-z][a-z0-9+.-]*:[^>\s]*>", re.I)
BARE_URL = re.compile(r"\b[a-z][a-z0-9+.-]*://\S+", re.I)
# A reference-style link definition, `[1]: https://...`, is a whole line.
LINK_DEF = re.compile(r"^\s*\[[^\]]+\]:\s*\S+")

# `#543` or `owner/repo#543`. The lookbehind keeps out `&#123;`, a `C#10`, and
# an anchor inside a path. A bare hex colour, `#123456`, still matches: big
# repos have issues that high. The way out is code ticks, which every code
# span gets: a colour written as `#123456` is skipped.
GITHUB = re.compile(
    r"(?<![\w&#/])((?:[\w.-]+/[\w.-]+)?#\d{1,7})(?![\w])"
)
# `#1` on its own is "the first", a rank, as often as it is an issue; and a
# reference that low is rarely what a reply points at. Two digits and up.
MIN_DIGITS = 2


def prose_lines(text):
    """Yield each line outside a fenced block, a blockquote and a link
    definition. Quoted text is someone else's words, and fenced text is code
    or output the reader copies, not a reference they open."""
    in_fence = False
    opener = ""
    for line in text.splitlines():
        stripped = line.strip()
        marker = FENCE.match(stripped)
        if in_fence:
            # A block closes only on a run of its opener's character at least
            # as long, with nothing after it, as in copyable-command.py.
            if (marker is not None and marker.group(1)[0] == opener[0]
                    and len(marker.group(1)) >= len(opener)
                    and stripped == marker.group(1)):
                in_fence = False
            continue
        if marker:
            in_fence, opener = True, marker.group(1)
            continue
        if QUOTE.match(line) or LINK_DEF.match(line):
            continue
        yield line


def strip_linked(line):
    """The line with its code spans, links and URLs blanked out."""
    for pattern in (CODE_SPAN, INLINE_LINK, AUTOLINK, BARE_URL):
        line = pattern.sub(" ", line)
    return line


def findings(text):
    """Yield each bare reference once, in the order the reply gives them."""
    seen = set()
    for line in prose_lines(text):
        line = strip_linked(line)
        found = [m.group(1) for m in GITHUB.finditer(line)
                 if len(m.group(1).rsplit("#", 1)[1]) >= MIN_DIGITS]
        found += [key for _, key in tracker_keys(line)]
        for ref in found:
            if ref not in seen:
                seen.add(ref)
                yield ref


def main():
    try:
        hook = json.loads(os.environ["PAYLOAD"])
    except (ValueError, KeyError):
        return
    if hook.get("stop_hook_active"):
        return
    found = list(findings(turn_text(hook)))
    if not found:
        return
    shown = ", ".join(found[:8]) + (" and more" if len(found) > 8 else "")
    reason = (
        "That reply names " + shown + " without a link, so the user cannot "
        "open them. Re-issue the reply with each reference as a markdown "
        "link, the reference as the link text: "
        "`[PR #543](https://github.com/<owner>/<repo>/pull/543)`. Build a "
        "GitHub URL from the repo's `origin` remote and a tracker URL from "
        "the site the machine-local guidance names; never guess a host. Say "
        "that the earlier version is replaced. If a reference has no URL you "
        "can get, leave it bare and say so in one line. If a match is not a "
        "reference at all, a hex colour such as #123456 or a code "
        "identifier, say so in one line instead of re-issuing, and write such "
        "values in code ticks from now on: code spans are skipped. The rule "
        "is the `make every reference I may open a link I can click` bullet "
        "in portable.md."
    )
    json.dump({
        "decision": "block",
        "reason": reason,
        "systemMessage": "That reply left references unlinked; a linked "
        "version follows.",
    }, sys.stdout)


main()
