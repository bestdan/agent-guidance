"""Where a PR, issue or ticket reference is in a reply, and the URL it opens.
Imported by the hook programs beside this file that act on one: bare-refs.py
reports a reference left bare when a reply ends, and link-refs.py links it on
screen while the reply is shown. One copy, so the two agree on what a reference
is and on which ones can be linked: bare-refs.py blocks only on the rest.
"""

import os
import re
import subprocess

from tracker_keys import tracker_keys

FENCE = re.compile(r"(`{3,}|~{3,})")
QUOTE = re.compile(r"^\s*>")

# Spans that are already a link, or are code: a reference inside one is left
# alone. Tried in this order at each position: a code span can hold brackets,
# and a link's text can hold a `#543`.
CODE_SPAN = r"(`+)(?:(?!\1).)+?\1"
# `[text](url)` and `[text][label]`, with one level of nested brackets in the
# text so `[PR #5 [draft]](url)` still counts as one link.
INLINE_LINK = r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\](?:\([^)\s]*(?:\s[^)]*)?\)|\[[^\]]*\])"
AUTOLINK = r"<[a-z][a-z0-9+.-]*:[^>\s]*>"
BARE_URL = r"\b[a-z][a-z0-9+.-]*://\S+"
PROTECTED = re.compile(
    "|".join("(?:%s)" % p for p in (CODE_SPAN, INLINE_LINK, AUTOLINK, BARE_URL)),
    re.I,
)
# A reference-style link definition, `[1]: https://...`, is a whole line.
LINK_DEF = re.compile(r"^\s*\[[^\]]+\]:\s*\S+")

# `#543` or `owner/repo#543`. The lookbehind keeps out `&#123;`, a `C#10`, and
# an anchor inside a path. A bare hex colour, `#123456`, still matches: big
# repos have issues that high. The way out is code ticks, which every code
# span gets: a colour written as `#123456` is skipped.
GITHUB = re.compile(r"(?<![\w&#/])((?:([\w.-]+/[\w.-]+))?#(\d{1,7}))(?![\w])")
# `#1` on its own is "the first", a rank, as often as it is an issue; and a
# reference that low is rarely what a reply points at. Two digits and up.
MIN_DIGITS = 2

# A repo a reply names other than through a `owner/repo#N`: a GitHub URL.
# The repo ends in a word character or a dash, and whatever follows it is not
# part of the name: a full stop, a comma, a backtick, a quote, a bracket.
# The host is matched whole and in any case: `GitHub.com` is GitHub, while
# `notgithub.com` and `gist.github.com` are not a repo host. A port, as in
# `ssh://git@github.com:22/o/x`, is skipped rather than read as the owner.
GITHUB_URL = re.compile(
    r"(?<![\w.-])(?:www\.)?github\.com(?::\d+)?[/:]"
    r"([\w.-]+/[\w.-]*?[\w-])(?:\.git)?"
    r"(?![\w-]|\.[\w-])",
    re.I,
)

# File extensions that end a path far more often than a repo name, so that
# `docs/guide.md#12`, a path with a numeric anchor, is not read as a repo.
# A short list on purpose: repos such as `vercel/next.js` end in `.js`.
PATH_EXTENSIONS = {
    "css", "go", "html", "json", "md", "py", "rb", "rs", "sh", "toml", "txt",
    "yaml", "yml",
}

# The tracker sites, as `PREFIX=URL` entries separated by commas or spaces,
# with `{key}` where the key goes and `*` as the prefix for any key. The
# machine-local configuration sets it, because a tracker host is private to
# whoever uses it: this repo is public, and a guessed host is a broken link
# that looks real. Unset, no tracker key is linked.
TRACKER_ENV = "AGENT_GUIDANCE_TRACKER_URLS"


class Scanner:
    """Tells prose lines from the rest, one line at a time, so a fenced block
    that spans two display batches is still known to be one. The state is
    plain data, so a hook can save it between calls."""

    def __init__(self, in_fence=False, opener=""):
        self.in_fence = in_fence
        self.opener = opener

    def state(self):
        return {"in_fence": self.in_fence, "opener": self.opener}

    def is_prose(self, line):
        """Whether line is outside a fenced block, a blockquote and a link
        definition. Quoted text is someone else's words, and fenced text is
        code or output the reader copies, not a reference they open."""
        stripped = line.strip()
        marker = FENCE.match(stripped)
        if self.in_fence:
            # A block closes only on a run of its opener's character at least
            # as long, with nothing after it, as in copyable-command.py.
            if (marker is not None and marker.group(1)[0] == self.opener[0]
                    and len(marker.group(1)) >= len(self.opener)
                    and stripped == marker.group(1)):
                self.in_fence = False
            return False
        if marker:
            self.in_fence, self.opener = True, marker.group(1)
            return False
        return not (QUOTE.match(line) or LINK_DEF.match(line))


def prose_lines(text):
    """Yield each prose line of text, as Scanner.is_prose decides."""
    scanner = Scanner()
    for line in text.splitlines():
        if scanner.is_prose(line):
            yield line


def open_segments(line):
    """Split line into (text, is_open) pieces, where an open piece is outside
    every code span, link and URL. Joined back, the pieces are the line."""
    pos = 0
    for match in PROTECTED.finditer(line):
        if match.start() > pos:
            yield line[pos:match.start()], True
        yield match.group(0), False
        pos = match.end()
    if pos < len(line):
        yield line[pos:], True


def references(segment):
    """Yield (start, end, ref) for each reference in an open segment, in order.
    A tracker key can sit inside a GitHub reference, as in `owner/ABC-12#34`;
    the GitHub reference wins, and the key inside it is not a reference."""
    github = list(GITHUB.finditer(segment))
    found = [(m.start(1), m.end(1), m.group(1)) for m in github
             if len(m.group(3)) >= MIN_DIGITS]
    # Every GitHub match shadows a key inside it, a one-digit `owner/ABC-12#3`
    # included, though only two digits and up count as a reference.
    found += [(m.start(), m.end(), key) for m, key in tracker_keys(segment)
              if not any(g.start(1) < m.end() and m.start() < g.end(1)
                         for g in github)]
    return sorted(found)


# The kind of a GitHub reference. Issues and PRs share one number sequence, so
# `#1612` alone does not say which it is: the word in front of it does. A
# closing keyword names the kind too, as in `Closes #12`. KIND_WORD is tested
# against the text right before a reference; LIST_JOIN against the text
# between two references, so `issues #1613 and #1614` names both.
KIND_WORD = re.compile(
    r"\b(?:PRs?|pull\s+requests?|issues?|discussions?"
    r"|close[sd]?|fix(?:e[sd])?|resolve[sd]?)[\s:]*$",
    re.I,
)
LIST_JOIN = re.compile(r"^\s*(?:,\s*(?:(?:and|or)\s+)?|(?:and|or|&)\s+)$", re.I)
LINK_TEXT = re.compile(r"!?\[((?:[^\[\]]|\[[^\[\]]*\])*)\]")
# Fenced blocks whose text is read as prose: a plain-text diagram or tree
# with no language, or one tagged as text. Command output tagged `console`,
# `log` or a language is copied as it stands, and left alone.
PROSE_FENCES = {"", "text", "txt"}


def visible(line):
    """line as a reader sees it: a link becomes its text, and a code span, an
    autolink or a URL becomes a space, so a reference inside it is exempt.
    A link's text is kept whole, code spans in it included: the reader still
    sees the number as the label they open, so `[`#12`](url)` is unkinded."""
    out, pos = [], 0
    for match in PROTECTED.finditer(line):
        out.append(line[pos:match.start()])
        text = LINK_TEXT.match(match.group(0))
        out.append(text.group(1) if text else " ")
        pos = match.end()
    out.append(line[pos:])
    return "".join(out)


def kind_lines(text):
    """Yield each line a reader takes as prose: the lines prose_lines gives,
    and the lines of a fenced block in PROSE_FENCES."""
    scanner = Scanner()
    fence_is_prose = False
    for line in text.splitlines():
        was_in_fence = scanner.in_fence
        if scanner.is_prose(line):
            yield line
        elif not was_in_fence and scanner.in_fence:
            # The language is the first word of the info string, as in
            # CommonMark: `text title="tree"` is a text fence.
            info = line.strip()[len(scanner.opener):].strip().lower()
            fence_is_prose = (info.split() or [""])[0] in PROSE_FENCES
        elif was_in_fence and scanner.in_fence and fence_is_prose:
            yield line


def unkinded(text):
    """Yield each GitHub reference that text names without saying whether it
    is a PR or an issue, once, in order. A link counts by its text, so
    `[#12](url)` is unkinded; code spans are exempt, and so is a path with a
    numeric anchor, which is no reference at all."""
    seen = set()
    for line in kind_lines(text):
        shown = visible(line)
        prev_end, prev_kinded = None, False
        for match in GITHUB.finditer(shown):
            repo = match.group(2)
            if repo and is_path(repo):
                continue
            start = match.start(1)
            kinded = bool(KIND_WORD.search(shown[:start])) or (
                prev_kinded and LIST_JOIN.match(shown[prev_end:start]) is not None)
            # A one-digit reference is never reported, but it still carries
            # its kind along a list: `issues #5 and #18` names both.
            prev_end, prev_kinded = match.end(1), kinded
            if len(match.group(3)) < MIN_DIGITS:
                continue
            ref = match.group(1)
            if not kinded and ref not in seen:
                seen.add(ref)
                yield ref


def is_path(repo):
    """Whether `owner/repo` is more likely a file path with an extension."""
    _, dot, ext = repo.rpartition(".")
    return bool(dot) and ext.lower() in PATH_EXTENSIONS


def origin_repo(cwd):
    """`owner/repo` of cwd's `origin` remote when it is on GitHub, else None."""
    if not cwd:
        return None
    try:
        url = subprocess.run(
            ["git", "-C", cwd, "remote", "get-url", "origin"],
            capture_output=True, text=True, timeout=2,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    match = GITHUB_URL.search(url)
    return match.group(1) if match else None


def named_repos(text):
    """Every `owner/repo` text names, through a reference or a GitHub URL,
    code and quotes included: a repo named anywhere makes a bare `#N` in the
    same reply ambiguous."""
    repos = {m.group(2) for m in GITHUB.finditer(text)
             if m.group(2) and not is_path(m.group(2))}
    repos |= {m.group(1) for m in GITHUB_URL.finditer(text)}
    return repos


def names_other_repo(text, origin):
    """Whether text names a repo other than origin. GitHub owner and repo
    names are case-insensitive, so `Me/Here` and `me/here` are one repo."""
    return bool({r.lower() for r in named_repos(text)} - {(origin or "").lower()})


def tracker_sites(environ=os.environ):
    """{prefix: URL template} from TRACKER_ENV, keeping only entries that
    name a prefix and carry `{key}` in an http(s) URL."""
    sites = {}
    for entry in re.split(r"[,\s]+", environ.get(TRACKER_ENV, "")):
        prefix, _, template = entry.partition("=")
        if prefix and "{key}" in template and re.match(r"https?://", template):
            sites[prefix] = template
    return sites


def url_for(ref, origin, foreign, sites):
    """The URL ref opens, or None when it cannot be built without a guess.

    origin is the repo a bare `#N` belongs to, and foreign whether the reply
    names any other repo: then a bare `#N` could be either, and is left alone.
    GitHub sends /issues/N on to /pull/N for a PR, so one URL serves both."""
    repo, hashed, number = ref.rpartition("#")
    if hashed:
        if repo and is_path(repo):
            return None
        repo = repo or (origin if not foreign else None)
        if not repo:
            return None
        return "https://github.com/%s/issues/%s" % (repo, number)
    prefix = ref.split("-", 1)[0]
    template = sites.get(prefix) or sites.get("*")
    return template.replace("{key}", ref) if template else None
