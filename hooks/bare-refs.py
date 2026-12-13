#!/usr/bin/env python3
"""Reports a PR, issue or ticket reference left bare in a reply, and a GitHub
reference that does not say whether it is an issue or a PR. Run by
hooks/bare-refs.sh.

Reads the Stop payload from PAYLOAD, finds the text of the turn that just
ended, and writes the hook response on stdout or nothing at all. The wrapper
carries the reasoning; this is the program it runs.
"""

import json
import os
import sys

from ref_links import (kinds_for, names_other_repo, open_segments, origin_repo,
                       prose_lines, references, tracker_sites, unkinded,
                       url_for)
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


def listed(refs):
    """refs as a short list for a block reason."""
    return ", ".join(refs[:8]) + (" and more" if len(refs) > 8 else "")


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
    # The kind check is separate: link-refs.sh links a bare `#NN` on screen,
    # but the link text it shows is still only the number. link-refs.sh puts
    # the kind in front of each number whose kind it found, and keeps what it
    # found in a cache, so a reference the cache knows was shown with its kind.
    # Only the cache is read here, so this judges what the screen could show.
    known = kinds_for(unkinded(text), origin, foreign, look_up=False)
    kindless = [ref for ref in unkinded(text) if known(ref) is None]
    if not found and not kindless:
        return
    if not found:
        # A kind alone never re-issues a reply: the reader would read it
        # twice for one word per number. The user is told instead.
        json.dump({"systemMessage": "That reply shows " + listed(kindless)
                   + " without saying whether each is an issue, a PR or a "
                   "discussion; no kind was found for them."}, sys.stdout)
        return
    reasons = []
    if found:
        reasons.append(
            "That reply names " + listed(found) + " without a link, so the "
            "user cannot open them. Re-issue the reply with each reference as "
            "a markdown link, the reference as the link text: "
            "`[PR #543](https://github.com/<owner>/<repo>/pull/543)`. Build a "
            "GitHub URL from the repo's `origin` remote and a tracker URL from "
            "the site the machine-local guidance names; never guess a host. "
            "If a reference has no URL you can get, leave it bare and say so "
            "in one line. If a match is not a reference at all, a hex colour "
            "such as #123456 or a code identifier, say so in one line instead "
            "of re-issuing, and write such values in code ticks from now on: "
            "code spans are skipped. The rule is the `make every reference I "
            "may open a link I can click` bullet in portable.md."
        )
    if kindless:
        reasons.append(
            "That reply names " + listed(kindless) + " without saying whether "
            "each is a PR or an issue, and GitHub numbers both from one "
            "sequence (discussions too). Re-issue it with the kind word "
            "before every number: "
            "`issue #1612`, `PR #1624`, `issues #1613 and #1614`, in prose, "
            "tables, link text and plain-text diagrams alike. When you do not "
            "know the kind, `gh api repos/<owner>/<repo>/issues/<n> --jq "
            ".html_url` tells you: its URL has /pull/ for a PR. Verbatim "
            "command output belongs in a fence tagged `console` or `log`, "
            "which is skipped, and a match that is no GitHub reference at all "
            "goes in code ticks. The rule is the `name the kind of every GitHub "
            "reference` bullet in portable.md."
        )
    json.dump({
        "decision": "block",
        "reason": " ".join(reasons) + " Say that the earlier version is "
        "replaced.",
        "systemMessage": "That reply left references unlinked or without "
        "their kind; a corrected version follows.",
    }, sys.stdout)


main()
