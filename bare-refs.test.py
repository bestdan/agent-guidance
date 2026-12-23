#!/usr/bin/env python3
"""Tests hooks/bare-refs.sh. Run by bare-refs.test.sh.

Reads the hook under test from HOOK and the repo root from ROOT, both set by
the wrapper, and prints one ok/FAIL line per case plus a failure count.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

hook = os.environ["HOOK"]
root = os.environ["ROOT"]
sys.path.insert(0, os.path.join(root, "hooks"))
from stop_turn import CORRECTION  # noqa: E402

# The runner may itself be a scripted session, which changes the wording.
os.environ.pop("CLAUDE_CODE_ENTRYPOINT", None)

fails = 0
tmp = tempfile.mkdtemp(prefix="bare-refs.")


def check(name, want, got):
    global fails
    if want == got:
        print("ok   " + name)
    else:
        fails += 1
        print("FAIL %s: want %r, got %r" % (name, want, got))


# The kind cache link-refs.sh fills lives in TMPDIR, so each run gets this
# suite's own. A fake gh on PATH logs any call: this hook reads the cache only.
FAKE_BIN = tempfile.mkdtemp(dir=tmp)
os.symlink(os.path.join(root, "scripts", "fake_gh.py"), os.path.join(FAKE_BIN, "gh"))
GH_LOG = os.path.join(tmp, "gh.log")


def cache_kinds(kinds):
    """Put kinds in the cache, as link-refs.sh leaves it after a lookup."""
    with open(os.path.join(tmp, "agent-guidance-ref-kinds.json"), "w") as fh:
        json.dump(kinds, fh)


def fire(payload, script=hook, extra_env=None):
    """Run the hook on one payload; return (exit code, parsed stdout or None)."""
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    env = dict(os.environ, TMPDIR=tmp, FAKE_GH_LOG=GH_LOG,
               PATH=FAKE_BIN + os.pathsep + os.environ.get("PATH", ""))
    env.pop("AGENT_GUIDANCE_TRACKER_URLS", None)
    env.update(extra_env or {})
    proc = subprocess.run(
        ["bash", script], input=raw, capture_output=True, text=True, env=env
    )
    out = proc.stdout.strip()
    return proc.returncode, (json.loads(out) if out else None)


def verdict(text, env=None, **extra):
    """"block" or "quiet" for a reply carried in last_assistant_message."""
    payload = {"hook_event_name": "Stop", "stop_hook_active": False,
               "last_assistant_message": text}
    payload.update(extra)
    code, body = fire(payload, extra_env=env)
    if code != 0:
        return "exit%d" % code
    if body is None:
        return "quiet"
    if "decision" not in body and body.get("systemMessage"):
        return "warn"
    ok = body.get("decision") == "block" and body.get("reason")
    return "block" if ok else "malformed"


# The incident behind the hook: a reply listing what broke, every reference in
# it bare, so the user could open none of them.
incident = """- The Codex sync changed in #1179 and dropped portable.md.
- The rule itself came in PR bestdan/agent-guidance#135.
- The follow-up is PRE-1056.

| PR | What |
| -- | ---- |
| #1330 | dashboard links |"""
check("the incident reply blocks", "block", verdict(incident))
linked = """- The Codex sync changed in [PR #1179](https://github.com/o/r/pull/1179).
- The rule came in [agent-guidance PR #135](https://github.com/o/a/pull/135).
- The follow-up is [PRE-1056](https://linear.app/x/issue/PRE-1056).

| PR | What |
| -- | ---- |
| [PR #1330](https://github.com/o/w/pull/1330) | dashboard links |"""
check("the incident with every reference linked is quiet", "quiet",
      verdict(linked))

# Each shape the hook claims to catch, alone, so a regex that stops matching
# one of them fails here rather than passing on the others.
check("a bare #NN blocks", "block", verdict("Merged #42."))
check("a bare tracker key blocks", "block", verdict("Filed ENG-9 for it."))
check("a reference in a table cell blocks", "block", verdict("| a |\n|-|\n| #42 |"))
check("a reference after link text on the same line blocks", "block",
      verdict("[PR #41](https://x/41) and #42"))

# What link-refs.sh links on screen is left out, so only a reference no hook
# can link forces a re-issue. Both decide through hooks/ref_links.py; these pin
# the wiring here, and link-refs.test.py pins each rule.
def repo(url):
    path = tempfile.mkdtemp(dir=tmp)
    subprocess.run(["git", "init", "-q", path], check=True)
    subprocess.run(["git", "-C", path, "remote", "add", "origin", url], check=True)
    return path


gh = repo("git@github.com:me/here.git")
trackers = {"AGENT_GUIDANCE_TRACKER_URLS": "PRE=https://linear.app/t/issue/{key}"}
check("owner/repo#NN is linked on screen, and quiet", "quiet",
      verdict("See PR bestdan/x#42 first."))
check("a bare #NN in a GitHub repo is quiet", "quiet", verdict("Merged PR #42.", cwd=gh))
check("a bare #NN blocks when the reply names another repo", "block",
      verdict("Merged #42, after o/x#17.", cwd=gh))
check("a bare #NN blocks when another repo's URL is in code ticks", "block",
      verdict("Cloned `https://github.com/o/x`; merged #42.", cwd=gh))
check("a path with an extension and a numeric anchor blocks", "block",
      verdict("Read docs/guide.md#12.", cwd=gh))
check("the origin repo in other casing does not make #NN block", "quiet",
      verdict("See issues ME/Here#15 and #42.", cwd=gh))
check("a configured tracker key is quiet", "quiet",
      verdict("Filed PRE-9.", env=trackers))
check("an unconfigured tracker key still blocks", "block",
      verdict("Filed ENG-9.", env=trackers))

# What must stay quiet: each of these is a shape a careless regex matches.
check("a reply with no reference is quiet", "quiet", verdict("Done. Tests pass."))
check("a single-digit #N is a rank, and quiet", "quiet",
      verdict("That is the #1 cause."))
check("a reference-style link is quiet", "quiet",
      verdict("See [PR #42][1].\n\n[1]: https://github.com/o/r/pull/42"))
check("a nested bracket in link text is quiet", "quiet",
      verdict("[PR #42 [draft]](https://github.com/o/r/pull/42)"))
check("an autolink is quiet", "quiet",
      verdict("<https://github.com/o/r/issues/42#issuecomment-99>"))
check("a URL fragment is quiet", "quiet",
      verdict("Read https://example.com/page#12 now."))
check("a code span is quiet", "quiet", verdict("Run `gh pr view #42` now."))
check("a fenced block tagged console is quiet", "quiet",
      verdict("Log:\n\n```console\n009bcb9 test: fix [#1514] (#1515)\n```"))
check("a blockquote is quiet", "quiet", verdict("You wrote:\n\n> fix #42"))
check("an HTML entity is quiet", "quiet", verdict("A &#123; entity."))
check("a # after a word is quiet", "quiet", verdict("Written in C#10, see red#99."))
# A bare colour blocks, since it is indistinguishable from a six-digit issue;
# code ticks are the documented way to write one.
check("a bare hex colour blocks", "block", verdict("Set it to #123456."))
check("a hex colour in code ticks is quiet", "quiet", verdict("Set it to `#123456`."))
code, body = fire({"hook_event_name": "Stop", "last_assistant_message": "#123456"})
check("the block reason names code ticks as the way out", True,
      "code ticks" in (body or {}).get("reason", ""))
check("a standard name is quiet", "quiet",
      verdict("Use UTF-8, SHA-256 and ISO-8601; see RFC-2119."))
check("a standard name that reaches replies is quiet", "quiet",
      verdict("Encode MPEG-4 with IEEE-754 floats on DDR-5."))
check("a quarter is quiet", "quiet", verdict("Due Q1-2026."))

# The kind check. Issues and PRs share one number sequence, so a `#NN` has to
# say which it is, even where link-refs.sh links it on screen. The incident: a
# milestone status reply whose tree mixed issues and PRs as bare numbers.
# link-refs.sh puts the kind in front of every number it can look up, so this
# hook only warns about the rest, and never re-issues a reply for a kind alone.
tree = """Nothing is unblocked.

```
issue #1609 done
  └─ issue #1612 in progress   ← #1624
```"""
check("an unkinded #NN in a GitHub repo warns, though it is linked", "warn",
      verdict("Merged #42.", cwd=gh))
check("an unkinded number in an untagged diagram warns", "warn",
      verdict(tree, cwd=gh))
check("the same diagram with every kind named is quiet", "quiet",
      verdict(tree.replace("← #1624", "← PR #1624"), cwd=gh))
check("a text-tagged diagram is checked too", "warn",
      verdict("```text\n#1612 open\n```", cwd=gh))
check("a console fence is output, and skipped", "quiet",
      verdict("```console\n$ git log\nfix [#1514] (#1515)\n```", cwd=gh))
check("link text without a kind warns", "warn",
      verdict("See [#42](https://github.com/me/here/pull/42).", cwd=gh))
check("a table cell without a kind warns", "warn",
      verdict("| PR |\n|-|\n| #42 |", cwd=gh))
check("issue, PR, pull request and plurals are kinds", "quiet",
      verdict("Issue #12, pull request #13, PRs #14 and #15, issues #16, #17, "
              "or #18.", cwd=gh))
check("a closing keyword names the kind", "quiet",
      verdict("The body says Closes #12.", cwd=gh))
check("a list breaks at a word that is not a join", "warn",
      verdict("Issue #12 waits on #13.", cwd=gh))
check("a kind word earlier in the line does not carry", "warn",
      verdict("The issue is that #12 broke.", cwd=gh))
check("a one-digit reference carries its kind along a list", "quiet",
      verdict("See issues #5 and #18, and PRs #7 and #12.", cwd=gh))
check("a code span inside link text is still link text", "warn",
      verdict("See [`#12`](https://github.com/me/here/pull/12).", cwd=gh))
check("a text fence with attributes is checked", "warn",
      verdict('```text title="tree"\n#42 open\n```', cwd=gh))
check("an indented console fence is skipped", "quiet",
      verdict("  ```console\n  fix (#42)\n  ```", cwd=gh))
check("a tilde console fence is skipped", "quiet",
      verdict("~~~console\nfix (#42)\n~~~", cwd=gh))
check("a reference-style link without a kind warns", "warn",
      verdict("See [#42][r].\n\n[r]: https://github.com/me/here/pull/42", cwd=gh))
check("a reference-style link with a kind is quiet", "quiet",
      verdict("See [PR #42][r].\n\n[r]: https://github.com/me/here/pull/42", cwd=gh))
check("a blockquote is exempt from the kind check", "quiet",
      verdict("You wrote:\n\n> see #42", cwd=gh))
code, body = fire({"hook_event_name": "Stop", "stop_hook_active": False,
                   "last_assistant_message": tree, "cwd": gh})
warning = (body or {}).get("systemMessage", "")
check("the warning names the unkinded reference and only it", True,
      "#1624" in warning and "#1609" not in warning)

# What link-refs.sh showed with its kind is not reported: the cache it fills
# says which kinds it found.
cache_kinds({"me/here#1624": "PR", "o/x#17": "issue"})
check("a number whose kind the cache knows is quiet", "quiet", verdict(tree, cwd=gh))
check("the cache is per repo", "warn",
      verdict(tree, cwd=repo("git@github.com:me/other.git")))
check("a bare #NN beside another repo is not taken for origin's", "block",
      verdict("Merged #1624, after o/x#17.", cwd=gh))
check("this hook never asks GitHub", False, os.path.exists(GH_LOG))

# When the reply is re-issued for a link anyway, the kinds the screen could
# not show ride along, so the one re-issue fixes both.
linkless = tree + "\nFiled ENG-9."
code, body = fire({"hook_event_name": "Stop", "stop_hook_active": False,
                   "last_assistant_message": linkless, "cwd": gh})
check("a link block leaves out a kind the screen showed", True,
      "ENG-9" in (body or {}).get("reason", "")
      and "name the kind" not in (body or {}).get("reason", ""))
cache_kinds({})
code, body = fire({"hook_event_name": "Stop", "stop_hook_active": False,
                   "last_assistant_message": linkless, "cwd": gh})
kind_reason = (body or {}).get("reason", "")
check("a link block names an unkinded reference, and only it", True,
      "names #1624 without saying" in kind_reason and "#1609" not in kind_reason)
check("the kind reason names its rule", True,
      "name the kind of every GitHub reference" in kind_reason)
with open(os.path.join(root, "portable.md")) as fh:
    check("portable.md carries the rule the kind reason names", True,
          "name the kind of every github reference" in fh.read().lower())

# The loop guard. On the continuation a block forces, stop_hook_active is true,
# and a reply that still has a reference it cannot link must not block again.
check("stop_hook_active silences it", "quiet",
      verdict(incident, stop_hook_active=True))

# The transcript path, for a payload with no last_assistant_message.
# copyable-command.test.py covers which turn it reads; this checks the wiring.
path = os.path.join(tmp, "t.jsonl")
with open(path, "w") as fh:
    fh.write(json.dumps({"type": "user", "message": {"content": "go"}}) + "\n")
    fh.write(json.dumps({"type": "assistant", "message": {
        "content": [{"type": "text", "text": incident}]}}) + "\n")
_, body = fire({"hook_event_name": "Stop", "stop_hook_active": False,
                "transcript_path": path})
check("a transcript reply blocks", "block", (body or {}).get("decision"))
check("a transcript block carries a reason", True,
      bool((body or {}).get("reason")))
check("an unparsable payload is quiet", (0, None), fire("not json"))

code, body = fire({"hook_event_name": "Stop", "last_assistant_message": incident})
reason = (body or {}).get("reason", "")
check("the block reason names each reference", True,
      all(r in reason for r in ("#1179", "PRE-1056", "#1330")))
check("the block reason leaves out a reference link-refs.sh links", False,
      "bestdan/agent-guidance#135" in reason)
# Without it the agent rewrites the whole reply below the one on screen.
check("the block asks for a marked correction, not a second copy", True,
      CORRECTION in (body or {}).get("reason", ""))
check("the block reason names the rule", True,
      "make every reference I may open a link I can click" in reason)
with open(os.path.join(root, "portable.md")) as fh:
    check("portable.md carries the rule the reason names", True,
          "make every reference I may open a link I can click" in fh.read())
check("the block carries a message for the user", True,
      bool((body or {}).get("systemMessage")))

# Registration. A hook file nobody registers is a check that never runs.
with open(os.path.join(root, "hooks", "hooks.json")) as fh:
    registered = json.load(fh)["hooks"].get("Stop", [])
commands = [h.get("command", "") for g in registered for h in g.get("hooks", [])]
check("hooks.json registers it on Stop", True,
      any(c.endswith("/hooks/bare-refs.sh") for c in commands))

# A wrapper whose program is gone must still exit 0 and say nothing: a Stop
# hook that failed closed would hold every turn in every session open.
lone_dir = tempfile.mkdtemp(prefix="bare-refs-lone.")
lone = os.path.join(lone_dir, "bare-refs.sh")
shutil.copy(hook, lone)
check("a wrapper with no program is quiet", (0, None),
      fire({"hook_event_name": "Stop", "last_assistant_message": incident}, lone))
shutil.rmtree(lone_dir, ignore_errors=True)
shutil.rmtree(tmp, ignore_errors=True)

print("%d failures" % fails)
sys.exit(1 if fails else 0)
