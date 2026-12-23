#!/usr/bin/env python3
"""Names the list labels shown on screen that the agent did not write. Run by
hooks/label-context.sh, whose header carries the reasoning.
"""

import json
import os
import sys

from display_state import state_path


def main():
    try:
        hook = json.loads(os.environ["PAYLOAD"])
        with open(state_path(hook), encoding="utf-8") as fh:
            labels = json.load(fh).get("labels")
    except (OSError, ValueError, KeyError):
        return
    if not labels:
        return
    context = (
        "In your last turn some list numbers named two items, so the user's "
        "screen showed these labels instead of the numbers you wrote:\n"
        + "\n".join("- %s: %s" % (label, text) for label, text in labels)
        + "\nThey are from the last message of that turn that needed labels. "
        "Every other item in that message kept the number you wrote. An earlier "
        "message of the turn may have shown labels too, which are not listed. Read "
        "the user's answer by these labels, and use them if you name an item."
    )
    json.dump({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": context,
    }}, sys.stdout)


main()
