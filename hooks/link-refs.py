#!/usr/bin/env python3
"""Links each PR, issue or ticket reference in a reply as it is shown. Run by
hooks/link-refs.sh.

Reads the MessageDisplay payload from PAYLOAD and writes the hook response on
stdout, or nothing at all when nothing changes. The wrapper carries the
reasoning; this is the program it runs.
"""

import json
import os
import re
import sys
import tempfile

from ref_links import (Scanner, names_other_repo, open_segments, origin_repo,
                       references, tracker_sites, url_for)

# One small file per session, overwritten as the session goes. It carries what
# a batch cannot see on its own: whether an earlier batch of the same message
# opened a fenced block, or named a repo other than origin. Both are kept per
# message, because bare-refs.py judges one message, the turn's last.
STATE_DIR = os.path.join(tempfile.gettempdir(), "agent-guidance-link-refs")


def load_state(path, turn):
    try:
        with open(path, encoding="utf-8") as fh:
            state = json.load(fh)
        if state.get("turn") == turn:
            return state
    except (OSError, ValueError):
        pass
    return {"turn": turn, "origin": None, "origin_known": False,
            "messages": {}}


def save_state(path, state):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        os.replace(tmp, path)
    except OSError:
        pass


def link_line(line, resolve):
    """line with each reference resolve can build a URL for made a link."""
    out = []
    for segment, is_open in open_segments(line):
        if not is_open:
            out.append(segment)
            continue
        pos = 0
        for start, end, ref in references(segment):
            url = resolve(ref)
            if url is None:
                continue
            out.append(segment[pos:start])
            out.append("[%s](%s)" % (ref, url))
            pos = end
        out.append(segment[pos:])
    return "".join(out)


def rewrite(delta, scanner, resolve):
    """delta with its prose lines linked. Line endings are kept as they are,
    and a final line without one is still rewritten."""
    out = []
    for line in re.split(r"(?<=\n)", delta):
        if not line:
            continue
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        if scanner.is_prose(body):
            body = link_line(body, resolve)
        out.append(body + ending)
    return "".join(out)


def main():
    try:
        hook = json.loads(os.environ["PAYLOAD"])
    except (ValueError, KeyError):
        return
    delta = hook.get("delta")
    if not isinstance(delta, str) or not delta:
        return
    session = re.sub(r"[^\w-]", "", str(hook.get("session_id", ""))) or "none"
    path = os.path.join(STATE_DIR, session + ".json")
    state = load_state(path, hook.get("turn_id"))

    if not state["origin_known"]:
        state["origin"] = origin_repo(hook.get("cwd"))
        state["origin_known"] = True
    origin = state["origin"]
    sites = tracker_sites()

    message = str(hook.get("message_id", ""))
    saved = state["messages"].get(message, {})
    # The whole batch is read before any of it is linked, so a repo named
    # later in the same batch still holds back a bare `#N` above it.
    foreign = bool(saved.get("foreign")) or names_other_repo(delta, origin)
    scanner = Scanner(saved.get("in_fence", False), saved.get("opener", ""))
    shown = rewrite(delta, scanner,
                    lambda ref: url_for(ref, origin, foreign, sites))
    if hook.get("final"):
        state["messages"].pop(message, None)
    else:
        state["messages"][message] = dict(scanner.state(), foreign=foreign)
    save_state(path, state)

    if shown != delta:
        json.dump({"hookSpecificOutput": {
            "hookEventName": "MessageDisplay",
            "displayContent": shown,
        }}, sys.stdout)


main()
