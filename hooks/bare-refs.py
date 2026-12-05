#!/usr/bin/env python3
"""Reports a PR, issue or ticket reference left bare in a reply. Run by
hooks/bare-refs.sh.

Reads the Stop payload from PAYLOAD, finds the text of the turn that just
ended, and writes the hook response on stdout or nothing at all. The wrapper
carries the reasoning; this is the program it runs.
"""

import json
import os
import sys

from ref_links import (names_other_repo, open_segments, origin_repo, prose_lines,
                       references, tracker_sites, url_for)
from stop_turn import turn_text


def findings(text, resolve=None):
    """Yield each bare reference once, in the order the reply gives them,
    leaving out each one resolve(ref) can build a URL for."""
    seen = set()
    for line in prose_lines(text):
        for segment, is_open in open_segments(line):
            if not is_open:
                continue
            for _, _, ref in references(segment):
                if ref in seen:
                    continue
                seen.add(ref)
                if resolve is None or resolve(ref) is None:
                    yield ref


def main():
    try:
        hook = json.loads(os.environ["PAYLOAD"])
    except (ValueError, KeyError):
        return
    if hook.get("stop_hook_active"):
        return
    text = turn_text(hook)
    # link-refs.sh links on screen each reference this can resolve, so only
    # the rest is left for a re-issue. Both judge one message, the turn's last,
    # through the same module. link-refs.sh decides batch by batch, so a repo
    # named late in the message makes this block where the screen already
    # linked; a reference left bare on screen in the turn's last message is
    # always blocked on here. Earlier messages are not checked at all.
    origin = origin_repo(hook.get("cwd"))
    foreign = names_other_repo(text, origin)
    sites = tracker_sites()
    found = list(findings(text, lambda ref: url_for(ref, origin, foreign, sites)))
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
