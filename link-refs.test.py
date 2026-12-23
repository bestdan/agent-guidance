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

# Every run finds scripts/fake_gh.py as `gh`, so no test reaches GitHub. It
# knows the kinds in KINDS and logs each call to GH_LOG.
FAKE_BIN = tempfile.mkdtemp(dir=tmp)
os.symlink(os.path.join(root, "scripts", "fake_gh.py"), os.path.join(FAKE_BIN, "gh"))
GH_LOG = os.path.join(tmp, "gh.log")
KINDS = {"me/here#701": "PullRequest", "me/here#702": "Issue",
         "me/here#703": "Discussion", "o/x#704": "PullRequest",
         "me/here#705": "Issue", "me/here#706": "PullRequest",
         "me/here#707": "PullRequest", "me/here#708": "Issue",
         "me/here#709": "Issue", "me/here#710": "PullRequest",
         "me/here#711": "Issue"}


def gh_calls():
    try:
        with open(GH_LOG) as fh:
            return len(fh.readlines())
    except OSError:
        return 0


def fire(payload, script=hook, trackers=TRACKERS, kinds=None):
    """Run the hook on one payload; return (exit code, parsed stdout or None)."""
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    env = dict(os.environ, TMPDIR=tmp, FAKE_GH_LOG=GH_LOG,
               FAKE_GH_KINDS=json.dumps(KINDS if kinds is None else kinds),
               PATH=FAKE_BIN + os.pathsep + os.environ.get("PATH", ""))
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


# The kind. GitHub numbers issues and PRs from one sequence, so the word goes
# in front of each number whose kind one `gh` call finds. Numbers 7xx are the ones fake_gh.py knows,
# so the cache they fill leaves every other case here as it was.
PULL = "https://github.com/%s/issues/%s"
check("a bare #NN gets its kind as well as its link",
      "Merged [PR #701](%s)." % (PULL % ("me/here", 701)), shown(["Merged #701."]))
check("an issue is named an issue",
      "[issue #702](%s) is open" % (PULL % ("me/here", 702)), shown(["#702 is open"]))
check("a discussion is named a discussion",
      "[discussion #703](%s)" % (PULL % ("me/here", 703)), shown(["#703"]))
check("owner/repo#NN gets its kind",
      "[PR o/x#704](%s)" % (PULL % ("o/x", 704)), shown(["o/x#704"]))
check("an existing link without a kind gets one in its text",
      "See [PR #706](https://github.com/me/here/pull/706).",
      shown(["See [#706](https://github.com/me/here/pull/706)."]))
check("each number of a list gets its own kind",
      "[PR #707](%s) and [issue #708](%s)" % (PULL % ("me/here", 707), PULL % ("me/here", 708)),
      shown(["#707 and #708"]))
check("a plain-text fence gets the kind but no link",
      "```\nissue #705 open\n```\n", shown(["```\n#705 open\n```\n"]))
check("a fence opened in an earlier batch still gets the kind",
      "```text\nissue #709 open\n```\n", shown(["```text\n", "#709 open\n```\n"]))
for name, text in [
    ("a console fence", "```console\nfix (#710)\n```\n"),
    ("a code span", "Run `gh pr view #710` now."),
    ("a blockquote", "> see #710"),
]:
    check(name + " gets no kind", text, shown([text]))
check("a number GitHub does not know is only linked",
      "[#799](%s)" % (PULL % ("me/here", 799)), shown(["#799"]))
# Another repo in the message. The reported reply linked an item of another repo
# and `[#27]` of its own, then said "#27" twice more: both stayed bare.
check("a #NN origin has is linked beside another repo, its kind named or not",
      "[issue #711](%s), issue [#711](%s). Also [PR o/x#704](%s)"
      % (PULL % ("me/here", 711), PULL % ("me/here", 711), PULL % ("o/x", 704)),
      shown(["#711, issue #711. Also o/x#704"]))
check("a #NN means the item the message already linked, with no lookup needed",
      "See https://github.com/o/y/issues/9, PR [#42](https://github.com/me/here/issues/42).\n"
      "On PR [#42](%s)" % (ISSUE % ("me/here", 42)),
      shown(["See https://github.com/o/y/issues/9, PR [#42](https://github.com/me/here/issues/42).\n",
             "On PR #42"], kinds="not json"))
check("a #NN the message gives to another repo links there, not to origin",
      "PR [o/x#701](%s), then PR [#701](%s)" % (PULL % ("o/x", 701), PULL % ("o/x", 701)),
      shown(["PR o/x#701, then PR #701"]))
check("a #NN the message gives to two repos stays bare",
      "PR [o/x#701](%s), PR [me/here#701](%s), PR #701"
      % (PULL % ("o/x", 701), PULL % ("me/here", 701)),
      shown(["PR o/x#701, PR me/here#701, PR #701"]))
check("an organisation's discussion URL gives a #NN no repo",
      "See https://github.com/orgs/o/discussions/715, then discussion #715",
      shown(["See https://github.com/orgs/o/discussions/715, then discussion #715"]))
check("a #NN takes the repo a later line of the same batch gives it",
      "PR [#701](%s) is open\nIt is PR [o/x#701](%s)\n"
      % (PULL % ("o/x", 701), PULL % ("o/x", 701)),
      shown(["PR #701 is open\nIt is PR o/x#701\n"]))
check("a #NN with a leading zero is linked beside another repo",
      "[PR o/x#704](%s) and [issue #0711](%s)"
      % (PULL % ("o/x", 704), PULL % ("me/here", "0711")),
      shown(["o/x#704 and #0711"]))
check("a reference that names its kind gets no second one",
      "PR [#701](%s)" % (PULL % ("me/here", 701)), shown(["PR #701"]))

before = gh_calls()
shown(["Merged #701 and #702."])
check("a kind already looked up is not asked again", 0, gh_calls() - before)
before = gh_calls()
shown(["#710, #711 and #799."])
check("one batch asks once, however many numbers it holds", 1, gh_calls() - before)
before = gh_calls()
shown(["See o/x#704.\n", "#798 one\n", "#798 two\n", "#798 three\n"])
check("a number GitHub does not know is asked once a message", 1, gh_calls() - before)
before = gh_calls()
shown(["See https://github.com/o/y/issues/9, PR [#797](https://github.com/me/here/pull/797).\n",
       "On PR #797"])
check("a kinded number the message gives a repo asks nothing", 0, gh_calls() - before)
before = gh_calls()
shown(["Issue #712 and PR #713."])
check("a batch whose references all name a kind asks nothing", 0, gh_calls() - before)
check("a leading zero does not cost the batch its kinds",
      "[issue #0731](%s) and [PR #732](%s)" % (PULL % ("me/here", "0731"), PULL % ("me/here", 732)),
      shown(["#0731 and #732"], kinds={"me/here#731": "Issue", "me/here#732": "PullRequest"}))
check("a failed lookup still links",
      "[#720](%s)" % (PULL % ("me/here", 720)), shown(["#720"], kinds="not json"))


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


# The "another repo" state is per message: a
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

# A batch with no unkinded reference never reads the kind cache: most batches
# are like that, and link-refs.sh runs on every one.
sys.path.insert(0, os.path.join(root, "hooks"))
import ref_links  # noqa: E402


def no_cache():
    raise AssertionError("the kind cache was read")


def uncached(refs, origin):
    """What kinds_for answers for #42, or the error when it read the cache."""
    try:
        return ref_links.kinds_for(refs, lambda number: origin, set())("#42")
    except AssertionError as err:
        return str(err)


load_kinds, ref_links.load_kinds = ref_links.load_kinds, no_cache
try:
    check("a batch with no unkinded reference leaves the cache alone", None,
          uncached([], "me/here"))
    check("a batch whose references name no repo leaves the cache alone",
          None, uncached(["#42"], None))
finally:
    ref_links.load_kinds = load_kinds

shutil.rmtree(tmp, ignore_errors=True)
print("%d failures" % fails)
sys.exit(1 if fails else 0)
