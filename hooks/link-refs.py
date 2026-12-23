#!/usr/bin/env python3
"""Links each PR, issue or ticket reference in a reply as it is shown, and
relabels a list number that would name two items. Run by
hooks/link-refs.sh.

Reads the MessageDisplay payload from PAYLOAD and writes the hook response on
stdout, or nothing at all when nothing changes. The wrapper carries the
reasoning; this is the program it runs.
"""

import json
import os
import re
import sys

from display_state import STATE_DIR, state_path
from list_labels import Labeler
from ref_links import (Scanner, add_kinds, kinds_for, named_items,
                       names_other_repo, open_segments, origin_repo, references, tracker_sites,
                       unkinded_in_line, url_for)

# One small file per session, overwritten as the session goes. It carries what
# a batch cannot see on its own: whether an earlier batch of the same message
# opened a fenced block, named a repo other than origin, or said which repo a
# number is in, and which list labels are used. All are kept per message.
# `labels` holds the labels shown for the turn's last reply that needed any, for
# label-context.py.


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
        # Private: it holds words from the reply, and label-context.py puts them
        # in the next prompt. chmod covers a directory an older version made.
        os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)
        os.chmod(STATE_DIR, 0o700)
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


def lines_of(delta):
    """(body, ending) for each line of delta, a final line without an ending
    included."""
    for line in re.split(r"(?<=\n)", delta):
        if line:
            body = line.rstrip("\r\n")
            yield body, line[len(body):]


def unkinded_refs(delta, scanner):
    """Every reference in delta that names no kind, read on a copy of
    scanner so the batch can be read again to rewrite it."""
    copy = Scanner(**scanner.state())
    return {ref for body, _ in lines_of(delta) if copy.reads_as_prose(body)
            for _, ref in unkinded_in_line(body)}


def bare_refs(delta, scanner):
    """Every `#N` with no repo that rewrite could link in delta, whether or not
    it names its kind. Read on a copy of scanner, like unkinded_refs."""
    copy = Scanner(**scanner.state())
    return {ref for body, _ in lines_of(delta) if copy.is_prose(body)
            for segment, is_open in open_segments(body) if is_open
            for _, _, ref in references(segment) if ref.startswith("#")}


def rewrite(delta, scanner, resolve, kind_of, relabel, end_list):
    """delta with its prose lines relabelled and linked, and the kind put before
    each GitHub reference that kind_of knows. The body of a plain-text fence gets the kind
    but no link. end_list is called at each line that ends a list without being
    prose. Line endings are kept as they are,
    and a final line without one is still rewritten."""
    out = []
    for body, ending in lines_of(delta):
        was_in_fence = scanner.in_fence
        if scanner.is_prose(body):
            body = add_kinds(link_line(relabel(body), resolve), kind_of)
        elif was_in_fence and scanner.in_fence and scanner.fence_is_prose:
            body = add_kinds(body, kind_of)
        elif not was_in_fence and body[:1].strip():
            # A fence or a quote at the margin ends a markdown list.
            end_list()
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
    path = state_path(hook)
    state = load_state(path, hook.get("turn_id"))

    if not state["origin_known"]:
        state["origin"] = origin_repo(hook.get("cwd"))
        state["origin_known"] = True
    origin = state["origin"]
    sites = tracker_sites()

    message = str(hook.get("message_id", ""))
    saved = state["messages"].get(message, {})
    # The whole batch is read before any of it is linked, so what a later line
    # of the same batch says about a repo still counts for a `#N` above it.
    foreign = bool(saved.get("foreign")) or names_other_repo(delta, origin)
    scanner = Scanner(saved.get("in_fence", False), saved.get("opener", ""),
                      saved.get("fence_is_prose", False))
    items = dict(saved.get("items", {}))
    for number, repos in named_items(delta).items():
        items[number] = sorted(set(items.get(number, [])) | set(repos))

    def likely(number):
        """The repo the reply itself gives this number, else origin; None when
        the reply gives it two."""
        repos = {r.lower(): r for r in items.get(number, [])}
        if repos:
            return next(iter(repos.values())) if len(repos) == 1 else None
        return origin

    # Looked up once for the whole batch, so a reply naming ten numbers costs
    # one `gh` call, and none once the cache has them. With another repo in the
    # reply, the answer also decides whether a bare `#N` is origin's, unless the
    # reply gives that number a repo itself.
    refs = unkinded_refs(delta, scanner)
    if foreign:
        refs |= {ref for ref in bare_refs(delta, scanner)
                 if str(int(ref[1:])) not in items}
    asked = set(saved.get("asked", []))
    kind_of = kinds_for(refs, likely, asked)

    def home(number):
        if foreign and number not in items and kind_of("#" + number) is None:
            return None
        return likely(number)

    labeler = Labeler(saved.get("list"))
    labeler.reserve(delta)

    def relabel(line):
        shown_line, label = labeler.relabel(line)
        if label:
            if state.get("labels_of") != message:
                state["labels_of"], state["labels"] = message, []
            state["labels"].append(label)
        return shown_line

    shown = rewrite(delta, scanner, lambda ref: url_for(ref, home, sites),
                    kind_of, relabel, labeler.end_list)
    if hook.get("final"):
        state["messages"].pop(message, None)
    else:
        state["messages"][message] = dict(scanner.state(), foreign=foreign,
                                         items=items, asked=sorted(asked),
                                         list=labeler.state())
    save_state(path, state)

    if shown != delta:
        json.dump({"hookSpecificOutput": {
            "hookEventName": "MessageDisplay",
            "displayContent": shown,
        }}, sys.stdout)


main()
