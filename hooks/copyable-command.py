#!/usr/bin/env python3
"""Reports a `! <command>` that will not survive a copy. Run by
hooks/copyable-command.sh.

Reads the Stop payload from PAYLOAD, finds the text of the turn that just
ended, and writes the hook response on stdout or nothing at all. The wrapper
carries the reasoning; this is the program it runs.
"""

import json
import os
import re
import sys

from stop_turn import CORRECTION, turn_text

LIMIT = 100

# An inline code span: a run of backticks closed by a run of the same length. A
# command holding a backtick needs the longer run, ``! echo `pwd` ``, so a
# single-backtick pattern would stop at the inner one and measure a prefix.
# A fenced line is handled separately, because a fence can hold a continuation
# the span form cannot.
SPAN = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
FENCE = re.compile(r"(`{3,}|~{3,})")


def commands(text):
    """Yield (command, reason) for each `!` command in text that breaks the rule."""
    seen = set()
    lines = text.splitlines()
    in_fence = False
    opener = ""
    fence_cmd = None
    for line in lines:
        stripped = line.strip()
        marker = FENCE.match(stripped)
        # A block closes only on a run of its opener's character at least as
        # long, with nothing after it, so a ``` line inside ~~~ stays content.
        closes = (
            in_fence and marker is not None
            and marker.group(1)[0] == opener[0]
            and len(marker.group(1)) >= len(opener)
            and stripped == marker.group(1)
        )
        if closes or (not in_fence and marker is not None):
            if closes and fence_cmd is not None:
                cmd, extra = fence_cmd
                if extra:
                    yield cmd, "it spans more than one line of its code block"
            in_fence = not in_fence
            opener = "" if closes else marker.group(1)
            fence_cmd = None
            continue
        if in_fence:
            if fence_cmd is None and stripped.startswith("! "):
                fence_cmd = [stripped, False]
                yield from _check(stripped, seen)
            elif fence_cmd is not None and stripped:
                fence_cmd[1] = True
            continue
        if stripped.startswith("! "):
            yield from _check(stripped, seen)
            continue
        for match in SPAN.finditer(line):
            content = match.group(2)
            # CommonMark drops one space from each end when both are present.
            if len(content) >= 2 and content[0] == content[-1] == " " and content.strip():
                content = content[1:-1]
            if content.startswith("! "):
                yield from _check(content.strip(), seen)
    # A fence left open at the end still renders as one code block, and a copy
    # of it carries every line.
    if in_fence and fence_cmd is not None and fence_cmd[1]:
        yield fence_cmd[0], "it spans more than one line of its code block"


def _check(cmd, seen):
    if cmd in seen:
        return
    seen.add(cmd)
    if cmd.endswith("\\"):
        yield cmd, "it ends in a `\\` continuation"
    elif len(cmd) > LIMIT:
        yield cmd, f"it is {len(cmd)} characters, over the {LIMIT} that fit without wrapping"


def main():
    try:
        hook = json.loads(os.environ["PAYLOAD"])
    except (ValueError, KeyError):
        return
    if hook.get("stop_hook_active"):
        return
    findings = list(commands(turn_text(hook)))
    if not findings:
        return
    listed = "\n".join(
        f"- {reason}: {cmd[:80]}{'...' if len(cmd) > 80 else ''}"
        for cmd, reason in findings
    )
    reason = (
        "A command you handed the user will not survive a copy out of the "
        "terminal:\n" + listed + "\n"
        "Some terminals keep a soft wrap as a real newline in the copy, so the "
        "shell runs each fragment as its own command. Re-issue each one in a "
        "form that fits on one line: move a long path to a short fixed one, or "
        "write the command to a script at a short path and hand over "
        "`! bash <that path>`. Say which command each one replaces. The "
        "rule is the `A command you hand me to run` bullet in portable.md."
        + CORRECTION
    )
    json.dump({
        "decision": "block",
        "reason": reason,
        "systemMessage": "A command handed over in that reply may break when "
        "copied; check the follow-up before pasting it.",
    }, sys.stdout)


main()
