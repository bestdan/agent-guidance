#!/usr/bin/env python3
"""Tests hooks/link-refs.sh. Run by link-refs.test.sh.

Reads the hook under test from HOOK and the repo root from ROOT, both set by
the wrapper, and prints one ok/FAIL line per case plus a failure count.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid

hook = os.environ["HOOK"]
root = os.environ["ROOT"]
fails = 0
tmp = tempfile.mkdtemp(prefix="link-refs.")
TRACKERS = "PRE=https://linear.app/t/issue/{key}"


def check(name, want, got):
    global fails
    if want == got:
        print("ok   " + name)
    else:
        fails += 1
        print("FAIL %s: want %r, got %r" % (name, want, got))


def repo(url):
    """A git repo whose origin is url, for the hook's cwd."""
    path = tempfile.mkdtemp(dir=tmp)
    subprocess.run(["git", "init", "-q", path], check=True)
    if url:
        subprocess.run(["git", "-C", path, "remote", "add", "origin", url],
                       check=True)
    return path


GH = repo("git@github.com:me/here.git")
PLAIN = repo(None)


def fire(payload, script=hook, trackers=TRACKERS):
    """Run the hook on one payload; return (exit code, parsed stdout or None)."""
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    env = dict(os.environ, TMPDIR=tmp)
    env.pop("AGENT_GUIDANCE_TRACKER_URLS", None)
    if trackers:
        env["AGENT_GUIDANCE_TRACKER_URLS"] = trackers
    proc = subprocess.run(["bash", script], input=raw, capture_output=True,
                          text=True, env=env)
    out = proc.stdout.strip()
    return proc.returncode, (json.loads(out) if out else None)


def shown(batches, cwd=GH, **kw):
    """The text shown for one message delivered in batches, each batch either
    rewritten or, when the hook says nothing, shown as it came."""
    session, turn, message = (str(uuid.uuid4()) for _ in range(3))
    out = []
    for i, delta in enumerate(batches):
        _, body = fire({"hook_event_name": "MessageDisplay", "cwd": cwd,
                        "session_id": session, "turn_id": turn,
                        "message_id": message, "index": i,
                        "final": i == len(batches) - 1, "delta": delta}, **kw)
        out.append(((body or {}).get("hookSpecificOutput") or {})
                   .get("displayContent", delta))
    return "".join(out)


ISSUE = "https://github.com/%s/issues/%s"

# What it links: each shape on its own, so a regex that stops matching one
# fails here rather than passing on the others.
check("a bare #NN links to origin", "Merged [#42](%s)." % (ISSUE % ("me/here", 42)),
      shown(["Merged #42."]))
check("an https origin works too", "[#42](%s)" % (ISSUE % ("me/web", 42)),
      shown(["#42"], cwd=repo("https://github.com/me/web.git")))
check("owner/repo#NN links to that repo",
      "See [o/x#17](%s) first." % (ISSUE % ("o/x", 17)),
      shown(["See o/x#17 first."]))
check("a configured tracker key links",
      "Filed [PRE-9](https://linear.app/t/issue/PRE-9).",
      shown(["Filed PRE-9."]))
check("a * tracker entry links any key",
      "[ENG-9](https://j/browse/ENG-9)",
      shown(["ENG-9"], trackers="*=https://j/browse/{key}"))
check("a reference in a table cell links",
      "| [#42](%s) |\n" % (ISSUE % ("me/here", 42)), shown(["| #42 |\n"]))

# What it leaves alone, because a link there would be wrong or redundant.
check("a bare #NN with no GitHub origin stays", "Merged #42.",
      shown(["Merged #42."], cwd=PLAIN))
check("an unconfigured tracker key stays", "Filed ENG-9.", shown(["Filed ENG-9."]))
check("a tracker key with no configuration at all stays", "Filed PRE-9.",
      shown(["Filed PRE-9."], trackers=None))
check("a malformed tracker entry is ignored", "Filed PRE-9.",
      shown(["Filed PRE-9."], trackers="PRE=linear.app/{key},PRE2"))
check("a bare #NN stays when the same batch names another repo",
      "#42 and [o/x#17](%s)" % (ISSUE % ("o/x", 17)),
      shown(["#42 and o/x#17"]))
check("a bare #NN stays when an earlier batch named another repo",
      "See https://github.com/o/x/pull/3.\n#42",
      shown(["See https://github.com/o/x/pull/3.\n", "#42"]))
check("naming origin itself does not hold #NN back",
      "[me/here#15](%s) and [#42](%s)" % (ISSUE % ("me/here", 15), ISSUE % ("me/here", 42)),
      shown(["me/here#15 and #42"]))
for name, text in [
    ("an existing link", "[PR #42](https://github.com/o/r/pull/42)"),
    ("a code span", "Run `gh pr view #42` now."),
    ("a blockquote", "> fix #42"),
    ("a URL fragment", "Read https://example.com/page#12 now."),
    ("a single-digit rank", "That is the #1 cause."),
    ("a standard name", "Use UTF-8 and SHA-256."),
]:
    check(name + " is unchanged", text, shown([text]))

# A URL at the end of a sentence: the punctuation is not part of the repo.
check("a full stop after the origin URL does not hold #NN back",
      "See https://github.com/me/here. Then [#42](%s)" % (ISSUE % ("me/here", 42)),
      shown(["See https://github.com/me/here. Then #42"]))
check("a comma after another repo's URL holds #NN back",
      "See https://github.com/o/x, then #42",
      shown(["See https://github.com/o/x, then #42"]))
for name, text in [
    ("in code ticks", "Run `git clone https://github.com/o/x` then #42"),
    ("in bold", "See **github.com/o/x** then #42"),
    ("in parentheses after a full stop", "(see https://github.com/o/x.) then #42"),
    ("in quotes", 'Per "https://github.com/o/x" then #42'),
]:
    check("another repo's URL %s holds #NN back" % name, text, shown([text]))
check("another repo's URL with a capitalised host holds #NN back",
      "See GitHub.com/o/x then #42", shown(["See GitHub.com/o/x then #42"]))
check("another repo's www URL holds #NN back",
      "See https://www.github.com/o/x then #42",
      shown(["See https://www.github.com/o/x then #42"]))
check("a host that only ends in github.com does not hold #NN back",
      "See notgithub.com/o/x then %s" % "[#42](%s)" % (ISSUE % ("me/here", 42)),
      shown(["See notgithub.com/o/x then #42"]))
check("a path with an extension and a numeric anchor stays bare",
      "Read docs/guide.md#12 and [#42](%s)" % (ISSUE % ("me/here", 42)),
      shown(["Read docs/guide.md#12 and #42"]))
check("an uppercase extension is a path too",
      "Read docs/Guide.MD#12 and [#42](%s)" % (ISSUE % ("me/here", 42)),
      shown(["Read docs/Guide.MD#12 and #42"]))
check("an origin URL with a port links to that repo",
      "[#42](%s)" % (ISSUE % ("me/port", 42)),
      shown(["#42"], cwd=repo("ssh://git@github.com:22/me/port.git")))
check("an scp origin with an all-digit owner links to that repo",
      "[#42](%s)" % (ISSUE % ("123/repo", 42)),
      shown(["#42"], cwd=repo("git@github.com:123/repo.git")))
check("another repo's URL with a port holds #NN back",
      "See https://github.com:443/me/other then #42",
      shown(["See https://github.com:443/me/other then #42"]))
check("a repo whose name ends in .js still links",
      "[vercel/next.js#12345](%s)" % (ISSUE % ("vercel/next.js", 12345)),
      shown(["vercel/next.js#12345"]))
check("a one-digit reference on a tracker-shaped repo links nothing",
      "see owner/PRE-12#3 now", shown(["see owner/PRE-12#3 now"]))
check("the origin repo named in other casing does not hold #NN back",
      "[ME/Here#15](%s) and [#42](%s)" % (ISSUE % ("ME/Here", 15), ISSUE % ("me/here", 42)),
      shown(["ME/Here#15 and #42"]))
check("a tracker-shaped repo name links once, as the GitHub reference",
      "see [owner/PRE-12#34](%s) now" % (ISSUE % ("owner/PRE-12", 34)),
      shown(["see owner/PRE-12#34 now"]))


def turn(messages, session=None, cwd=GH):
    """The text shown for each message of one turn, each message one batch."""
    session = session or str(uuid.uuid4())
    turn_id, out = str(uuid.uuid4()), []
    for text in messages:
        _, body = fire({"hook_event_name": "MessageDisplay", "cwd": cwd,
                        "session_id": session, "turn_id": turn_id,
                        "message_id": str(uuid.uuid4()), "index": 0,
                        "final": True, "delta": text})
        out.append(((body or {}).get("hookSpecificOutput") or {})
                   .get("displayContent", text))
    return out


# The "another repo" state is per message, the span bare-refs.sh judges: a
# repo named in an earlier message, or an earlier turn, holds nothing back.
linked42 = "[#42](%s)" % (ISSUE % ("me/here", 42))
check("a repo named in an earlier message of the turn does not hold #NN back",
      linked42, turn(["See o/x#17.", "#42"])[1])
session = str(uuid.uuid4())
turn(["See o/x#17 and #42."], session=session)
check("a repo named in an earlier turn does not hold #NN back",
      [linked42], turn(["#42"], session=session))

# A fenced block opened in one batch and closed in a later one: the state file
# carries it, so the reference inside is left alone and the one after links.
check("a fence across batches is respected",
      "```\nfix #42\n" + "```\n[#43](%s)" % (ISSUE % ("me/here", 43)),
      shown(["```\nfix #42\n", "```\n#43"]))
check("line endings and a final partial line are kept",
      "[#42](%s)\r\n\nend [#43](%s)" % (ISSUE % ("me/here", 42), ISSUE % ("me/here", 43)),
      shown(["#42\r\n\n", "end #43"]))

# Failure paths: Claude Code shows the original text when the hook says nothing.
check("an unparsable payload is quiet", (0, None), fire("not json"))
check("an empty delta is quiet", (0, None),
      fire({"hook_event_name": "MessageDisplay", "delta": ""}))
check("a batch with nothing to link is quiet", (0, None),
      fire({"hook_event_name": "MessageDisplay", "cwd": GH, "delta": "Done.\n"}))
lone_dir = tempfile.mkdtemp(prefix="link-refs-lone.")
lone = os.path.join(lone_dir, "link-refs.sh")
shutil.copy(hook, lone)
check("a wrapper with no program is quiet", (0, None),
      fire({"hook_event_name": "MessageDisplay", "cwd": GH, "delta": "#42"}, lone))
shutil.rmtree(lone_dir, ignore_errors=True)

# Registration. A hook file nobody registers is a check that never runs.
with open(os.path.join(root, "hooks", "hooks.json")) as fh:
    registered = json.load(fh)["hooks"].get("MessageDisplay", [])
commands = [h.get("command", "") for g in registered for h in g.get("hooks", [])]
check("hooks.json registers it on MessageDisplay", True,
      any(c.endswith("/hooks/link-refs.sh") for c in commands))

shutil.rmtree(tmp, ignore_errors=True)
print("%d failures" % fails)
sys.exit(1 if fails else 0)
