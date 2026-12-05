"""What a tracker key looks like. Imported by the hook programs beside this file
that look for one: prose-context.py in a code comment, bare-refs.py in a reply.
One copy, so the two cannot disagree about what counts as a key.
"""

import re

# Two letters minimum, and letters only. Real keys are PRE-999, ENG-9,
# ABC-142; a one-letter prefix is `X-11` and a prefix carrying a digit is
# `Q1-2026` far more often than either is a tracker. Jira permits a digit in a
# project key after the first character, so this gives up a key spelled that
# way, which is the direction that costs a missed pointer rather than a false
# one on every quarter named in a comment.
KEY = re.compile(r"(?<![A-Za-z0-9_-])([A-Z]{2,10})-(\d{1,6})(?![0-9])")

# Prefixes that spell a standard, an algorithm or a unit rather than a tracker.
# Snapshot, not a closed set: a prefix nobody listed produces a pointer that a
# reader dismisses, and a tracker key sharing a name with a standard goes
# unreported. A missing prefix costs a dismissed pointer in prose-context.py
# but one forced re-issue of the reply in bare-refs.py, so add one when a
# reply trips on it.
NOT_TRACKERS = {
    "AES", "ANSI", "ASCII", "BCP", "COVID", "CP", "CVE", "CWE", "DDR", "DSA",
    "EC", "ECMA", "EUC", "GB", "GMT", "GPT", "HTTP", "IEC", "IEEE", "IPV",
    "ISO", "KOI", "LATIN", "MAC", "MD", "MPEG", "PCI", "PEP", "RFC", "RGB",
    "RSA", "SHA", "SSL", "STD", "TLS", "UCS", "USB", "UTC", "UTF", "WCAG",
    "WIN",
}


def tracker_keys(text):
    """Yield (match, key) for each tracker key in text."""
    for match in KEY.finditer(text):
        if match.group(1) not in NOT_TRACKERS:
            yield match, match.group(0)
