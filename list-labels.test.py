#!/usr/bin/env python3
"""Tests hooks/list_labels.py and the hooks that use it. Run by
list-labels.test.sh, which sets ROOT to the repo root. Prints one ok/FAIL line
per case plus a failure count.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

root = os.environ["ROOT"]
sys.path.insert(0, os.path.join(root, "hooks"))
from list_labels import Labeler  # noqa: E402

fails = 0
tmp = tempfile.mkdtemp(prefix="list-labels.")


def check(name, want, got):
    global fails
    if want == got:
        print("ok   " + name)
    else:
        fails += 1
        print("FAIL %s: want %r, got %r" % (name, want, got))


def relabel(text):
    labeler = Labeler()
    labeler.reserve(text)
    return "\n".join(labeler.relabel(line)[0] for line in text.split("\n"))


# The incident behind the rule: four numbered steps, one of them holding
# lettered options, then three numbered decisions. "Do 2" named a step and a
# decision at once.
steps = """1. Move the valid parts
  - The minimum version.
2. Close the old PRs.
3. Fix the process. Options:
  - (a) Recommended: close any open nightly PR.
  - (b) Reuse one long-running branch.
4. Smaller prompt fixes.

Decisions for you

"""
incident = steps + """1. Should I do steps 1 and 2 now?
2. For step 3, option (a) or (b)?"""
incident_shown = steps + """- **B1.** Should I do steps 1 and 2 now?
- **B2.** For step 3, option (a) or (b)?"""

for name, text, want in (
    ("a second list gets a letter", incident, incident_shown),
    ("a third list gets the next letter",
     "1. a\n\nX\n\n1. b\n\nY\n\n1. c",
     "1. a\n\nX\n\n- **B1.** b\n\nY\n\n- **C1.** c"),
    ("a lettered list keeps its letter across a paragraph",
     "1. a\n2. b\n\nX\n\n1. c\n\nmore on c\n\n2. d",
     "1. a\n2. b\n\nX\n\n- **B1.** c\n\nmore on c\n\n- **B2.** d"),
    ("a list that counts onto a number already shown",
     "2. a\n\nX\n\n1. b\n2. c\n3. d",
     "2. a\n\nX\n\n1. b\n- **B2.** c\n- **B3.** d"),
    ("a list with another delimiter",
     "1. a\n2. b\n1) c\n2) d", "1. a\n2. b\n- **B1)** c\n- **B2)** d"),
    ("a list with another delimiter after a blank line",
     "1. a\n\n1) b", "1. a\n\n- **B1)** b"),
    ("a letter the reply uses itself is not reused",
     "B1: x\n\n1. a\n\nX\n\n1. b", "B1: x\n\n1. a\n\nX\n\n- **C1.** b"),
    ("a bold number keeps its form",
     "**1. A**\n\nX\n\n**1. B** c", "**1. A**\n\nX\n\n**B1. B** c"),
    ("a plain list between bold numbers does not take their count",
     "**1. A**\n\n1. x\n\n**2. B**", "**1. A**\n\n- **B1.** x\n\n**2. B**"),
    ("a bold sequence keeps one letter around the plain lists in it",
     "1. a\n\n**1. A**\n\n1. x\n\n**2. B**",
     "1. a\n\n**B1. A**\n\n- **C1.** x\n\n**B2. B**"),
    ("lists under separate bullets",
     "- X\n  1. a\n- Y\n  1. b", "- X\n  1. a\n- Y\n  - **B1.** b"),
    ("a list inside a numbered item takes the item's number",
     "1. a\n2. b\n   1. c\n   2. d\n3. e",
     "1. a\n2. b\n   - **2a.** c\n   - **2b.** d\n3. e"),
    ("two lists inside one item do not share a letter",
     "1. a\n   - x\n     1. c\n   - y\n     1. d",
     "1. a\n   - x\n     - **1a.** c\n   - y\n     - **1b.** d"),
    ("a list four spaces inside an item",
     "1. a\n    1. b", "1. a\n    - **1a.** b"),
    ("a third level",
     "1. a\n   1. b\n      1. c", "1. a\n   - **1a.** b\n      - **1a.i.** c"),
):
    check(name, want, relabel(text))

for name, text in (
    ("one list", "1. a\n2. b\n   - x\n3. c"),
    ("a list continued after a paragraph", "1. a\n2. b\n\nX\n\n3. c"),
    ("another delimiter that counts on", "1. a\n2) b"),
    ("a list written 1. 1. 1., which markdown counts up", "1. a\n1. b\n1. c"),
    ("indented code", "1. a\n\nRun this:\n\n    1. x\n\t1. y"),
    ("a version number at the margin", "1. a\n\n1.2 is the version."),
    ("labels the reply wrote itself", "1. a\n\n- **Q1.** b\n- **Q2.** c"),
):
    check("left alone: " + name, text, relabel(text))


def fire(script, payload):
    proc = subprocess.run(["bash", os.path.join(root, "hooks", script)],
                          input=json.dumps(payload), capture_output=True,
                          text=True, env=dict(os.environ, TMPDIR=tmp))
    out = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, out.get("hookSpecificOutput") or {}


def show(turn, batches):
    out = []
    for i, delta in enumerate(batches):
        _, body = fire("link-refs.sh", {
            "session_id": "s", "turn_id": turn, "message_id": turn, "cwd": tmp,
            "final": i == len(batches) - 1, "delta": delta})
        out.append(body.get("displayContent", delta))
    return "".join(out)


# The hooks: one line per batch, so a label has to survive the saved state, and
# lists in code and quotes, which only link-refs.py knows to skip.
skipped = "\n\n```\n1. code\n```\n> 1. quote\n"
check("the display hook relabels across batches", incident_shown + skipped,
      show("t1", (incident + skipped).splitlines(True)))
# Markdown ends a list at a fence or a quote on the margin, so a 1 after it is
# a second 1 on screen. A 2 after it still counts on.
for name, text, want in (
    ("a fence", "1. a\n```\nx\n```\n1. b", "1. a\n```\nx\n```\n- **B1.** b"),
    ("a quote", "1. a\n\n> q\n\n1. b", "1. a\n\n> q\n\n- **B1.** b"),
    ("a fence, counting on", "1. a\n```\nx\n```\n2. b",
     "1. a\n```\nx\n```\n2. b"),
    ("an indented fence", "1. a\n   ```\nx\n   ```\n1. b",
     "1. a\n   ```\nx\n   ```\n1. b"),
):
    check("a list across " + name, want,
          show("fence", text.splitlines(True)))
show("t1", (incident + skipped).splitlines(True))
# The saved labels go into the next prompt, so no other user may write them.
check("the saved state is private to the user", 0o700, os.stat(
    os.path.join(tmp, "agent-guidance-link-refs")).st_mode & 0o777)
code, said = fire("label-context.sh", {"session_id": "s", "prompt": "B2 yes"})
context = said.get("additionalContext", "")
check("the next prompt tells the agent each label", (0, True, True, False),
      (code, "- B1: Should I do steps 1 and 2 now?" in context,
       "- B2: For step 3, option (a) or (b)?" in context, "code" in context))
show("t2", ["Done."])
check("a later reply with no labels clears them", (0, {}),
      fire("label-context.sh", {"session_id": "s", "prompt": "ok"}))
check("a session with no reply yet is quiet", (0, {}),
      fire("label-context.sh", {"session_id": "new", "prompt": "hi"}))

# A hook file nobody registers never runs.
with open(os.path.join(root, "hooks", "hooks.json")) as fh:
    registered = json.load(fh)["hooks"].get("UserPromptSubmit", [])
check("hooks.json registers label-context.sh on UserPromptSubmit", True,
      any(h["command"].endswith("/hooks/label-context.sh")
          for g in registered for h in g["hooks"]))

shutil.rmtree(tmp, ignore_errors=True)
print("%d failures" % fails)
sys.exit(1 if fails else 0)
