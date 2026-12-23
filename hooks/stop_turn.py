"""The reply text a Stop hook checks. Imported by the Stop hooks' programs
beside this file, which `python3 hooks/<name>.py` puts on the import path.
"""

import json
import os

# What correction() asks for when a person is reading. The blocked reply stays on
# screen, so a rewrite of it reads as a second copy with no visible start.
# The heading marks where the correction begins, and is shared so that two hooks
# blocking one reply ask for one correction.
CORRECTION = (
    " The reply is already on the user's screen and stays there, so do not "
    "repeat it: write only the correction. Start with a `---` line, a blank "
    "line, then the heading `## \u26a0\ufe0f Correction to the reply above`, once "
    "even if several checks reported. Under it give only the corrected items, "
    "each with enough words to recognise it, and nothing that was already "
    "right. Say in one line that the rest of the reply stands."
)

# What it asks for in a scripted `claude -p` run. The caller reads only the last
# message, so a correction alone would lose the answer.
FULL_REPLY = (
    " This is a scripted run whose caller reads only your last message, so "
    "write the whole reply again with these corrections made, and do not "
    "mention the earlier version."
)


def correction():
    """How the follow-up should look; every blocking Stop hook's reason ends
    with it.

    Claude Code sets CLAUDE_CODE_ENTRYPOINT to `sdk-cli` for `claude -p` and
    keeps a value it inherits. An app that drives the same mode for a person
    sets its own, so it gets CORRECTION, and so does a script started from
    inside that app.
    """
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli":
        return FULL_REPLY
    return CORRECTION


def turn_text(hook):
    """The assistant text of the turn that just ended."""
    last = hook.get("last_assistant_message")
    if isinstance(last, str) and last:
        return last
    path = hook.get("transcript_path")
    if not path:
        return ""
    texts = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                try:
                    entry = json.loads(raw)
                except ValueError:
                    continue
                if entry.get("isSidechain"):
                    continue
                kind = entry.get("type")
                content = (entry.get("message") or {}).get("content")
                # A loaded skill or a subagent's report arrives mid-turn as an
                # isMeta user entry, and does not start a new turn.
                if kind == "user" and not entry.get("isMeta") and _is_prompt(content):
                    texts = []
                elif kind == "assistant" and isinstance(content, list):
                    texts.extend(
                        c.get("text", "") for c in content
                        if isinstance(c, dict) and c.get("type") == "text"
                    )
    except OSError:
        return ""
    return "\n".join(texts)


def _is_prompt(content):
    """A user entry that starts a turn, rather than one carrying a tool result."""
    if isinstance(content, str):
        return True
    if isinstance(content, list):
        return not any(
            isinstance(c, dict) and c.get("type") == "tool_result" for c in content
        )
    return False
