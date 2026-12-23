"""Where link-refs.py keeps what it knows about the reply on screen. Shared with
label-context.py, which reads it when the user answers.
"""

import os
import re
import tempfile

STATE_DIR = os.path.join(tempfile.gettempdir(), "agent-guidance-link-refs")


def state_path(hook):
    """The state file of the session a hook payload belongs to."""
    session = re.sub(r"[^\w-]", "", str(hook.get("session_id", ""))) or "none"
    return os.path.join(STATE_DIR, session + ".json")
