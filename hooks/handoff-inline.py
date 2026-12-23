#!/usr/bin/env python3
"""Reports a handoff pasted into the reply instead of written to a file. Run by
hooks/handoff-inline.sh.

Reads the Stop payload from PAYLOAD, finds the text of the turn that just
ended, and writes the hook response on stdout or nothing at all. The wrapper
carries the reasoning; this is the program it runs.
"""

import json
import os
import re
import sys

from stop_turn import correction, turn_text

# More lines than this in one block reads as a body, not a pointer. The pointer
# the rule asks for is one line.
MAX_LINES = 3

FENCE = re.compile(r"(`{3,}|~{3,})")
QUOTE = re.compile(r"^\s*>")

# Info strings that mark a fenced block as a diff, and the line prefixes a
# unified diff allows: context (space), removal, addition, hunk header, and
# "\ No newline at end of file".
DIFF_INFO = {"diff", "patch"}
DIFF_LINE = re.compile(r"^(?: |-|\+|@@|\\)")
# The extended header lines `git diff` writes above each file's hunks, matched
# by shape so a prompt line that only starts with one of these words is not one.
GIT_HEADER = re.compile(
    r"^(?:diff --git a/\S"
    r"|index [0-9a-f]+\.\.[0-9a-f]+(?: [0-7]{6})?$"
    r"|(?:new|deleted) file mode [0-7]{6}$"
    r"|(?:old|new) mode [0-7]{6}$"
    r"|(?:dis)?similarity index \d+%$"
    r"|(?:rename|copy) (?:from|to) \S"
    r"|Binary files .+ differ$)"
)

# Phrases that address another agent picking up work. A long code block or
# quote without one is ordinary content: a log, a diff, a quoted rule.
CUES = re.compile(
    r"\bpick(?:ing)? (?:it |this |the work )?up\b"
    r"|\bhand(?:ing)?[- ]?off\b"
    r"|\benter(?:ing)? the worktree\b"
    r"|\bEnterWorktree\b"
    r"|\bfollow it\b"
    r"|\b(?:the|a) previous (?:agent|session)\b"
    r"|\byou are (?:continuing|picking up|taking over)\b"
    r"|\byour task is\b",
    re.I,
)


def blocks(text):
    """Yield (kind, lines, info) for each fenced block and each blockquote in
    text. info is a code block's first info-string word, lowercased, and its
    lines lose up to the opening fence's indentation, as CommonMark strips it.
    """
    in_fence = False
    opener = ""
    info = ""
    indent = 0
    body = []
    quote = []
    for line in text.splitlines():
        stripped = line.strip()
        marker = FENCE.match(stripped)
        if in_fence:
            # A block closes only on a run of its opener's character at least
            # as long, with nothing after it, as in copyable-command.py.
            if (marker is not None and marker.group(1)[0] == opener[0]
                    and len(marker.group(1)) >= len(opener)
                    and stripped == marker.group(1)):
                yield "code block", body, info
                in_fence, body = False, []
            else:
                lead = len(line) - len(line.lstrip(" "))
                body.append(line[min(lead, indent):])
            continue
        if QUOTE.match(line):
            quote.append(line)
            continue
        if quote:
            yield "blockquote", quote, ""
            quote = []
        if marker is not None:
            in_fence, opener, body = True, marker.group(1), []
            words = stripped[len(opener):].split()
            info = words[0].lower() if words else ""
            indent = len(line) - len(line.lstrip(" "))
    if quote:
        yield "blockquote", quote, ""
    if in_fence:
        yield "code block", body, info


def is_diff(info, filled):
    """True for a code block tagged as a diff, or shaped as a unified diff: every
    line a diff line or a git header, with a hunk header or both a removal and
    an addition. A bulleted prompt starts its lines with `-` too, so that alone
    is not a diff.
    """
    if info in DIFF_INFO:
        return True
    filled = [ln for ln in filled if not GIT_HEADER.match(ln)]
    if not all(DIFF_LINE.match(ln) for ln in filled):
        return False
    starts = {ln[0] for ln in filled}
    return any(ln.startswith("@@") for ln in filled) or {"-", "+"} <= starts


def findings(text):
    """Yield (kind, line count) for each block that reads as a pasted handoff."""
    for kind, lines, info in blocks(text):
        filled = [ln for ln in lines if ln.strip(" >\t")]
        if kind == "code block" and is_diff(info, filled):
            continue
        if len(filled) > MAX_LINES and CUES.search("\n".join(lines)):
            yield kind, len(filled)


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
    listed = "\n".join(f"- a {kind} of {n} lines" for kind, n in found)
    reason = (
        "That reply pasted a handoff for another agent into the terminal:\n"
        + listed + "\n"
        "A copy out of the terminal carries a quote's `>` prefixes or a code "
        "block's indentation, so the prompt reaches the next agent mangled. "
        "Write the "
        "handoff to $HOME/src/worktrees/<repo>/.handoffs/YYYY-MM-DD-<topic>.md, "
        "beside the repo's worktrees and outside every checkout. Then "
        "re-issue it as one line in one fenced code block, such as `Read "
        "<absolute path> and follow it.`, and say that the pasted version is "
        "replaced. The rule is the "
        "`A handoff is a file` bullet in portable.md; the "
        "agent-guidance:handoff skill carries the steps."
        + correction()
    )
    json.dump({
        "decision": "block",
        "reason": reason,
        "systemMessage": "That reply pasted a handoff into the terminal; "
        "use the file pointer in the follow-up instead.",
    }, sys.stdout)


main()
