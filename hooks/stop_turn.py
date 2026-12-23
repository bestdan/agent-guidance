"""The reply text a Stop hook checks. Imported by the Stop hooks' programs
beside this file, which `python3 hooks/<name>.py` puts on the import path.
"""

import json
import os

# What correction() asks for when a person is reading. The blocked reply stays on
# screen, so the reply is written again whole, to be read alone, under a heading
# that shows where it starts. Two hooks blocking one reply share the heading.
CORRECTED_REPLY = (
    " Write the whole reply again with these corrections made, so that it can "
    "be read alone: not a list of changes, and nothing left out. Start with a "
    "`---` line, a blank line, then the heading `## \u26a0\ufe0f Corrected reply "
    "(replaces the one above)`, once even if several checks reported."
)

# What it asks for in a scripted `claude -p` run. The caller reads only the last
# message, which must read as the only one.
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
    sets its own, so it gets CORRECTED_REPLY, and so does a script started from
    inside that app.
    """
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli":
        return FULL_REPLY
    return CORRECTED_REPLY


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
