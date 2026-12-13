#!/usr/bin/env python3
"""A stand-in for `gh api graphql`, for the tests of the hooks that look up
whether a GitHub reference is an issue or a PR. A test links it into a
directory as `gh` and puts that directory first on PATH, so no test reaches
GitHub.

FAKE_GH_KINDS is a JSON object from `owner/repo#N` to a GraphQL type name
(`Issue`, `PullRequest`, `Discussion`); every other number is unknown. Each
call appends one line to the file FAKE_GH_LOG names, when it names one. Like
the real gh, a partial answer is printed whole and exits 1.
"""

import json
import os
import re
import sys

args = sys.argv[1:]
log = os.environ.get("FAKE_GH_LOG")
if log:
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(" ".join(args[:2]) + "\n")
if args[:2] != ["api", "graphql"]:
    sys.exit(1)
query = next((a[len("query="):] for a in args if a.startswith("query=")), "")
kinds = json.loads(os.environ.get("FAKE_GH_KINDS") or "{}")

# GitHub rejects a whole query with an Int literal that has a leading zero,
# and answers with errors and no data.
if re.search(r"number: 0\d", query):
    print(json.dumps({"errors": [{"message": "Expected NAME, actual: INT"}]}))
    sys.exit(1)

data, missing = {}, False
# The query is `r0: repository(owner: "o", name: "r") { n12: ... }` per repo.
for part in re.split(r"(?=\br\d+: repository\()", query)[1:]:
    head = re.match(r'(r\d+): repository\(owner: ("[^"]*"), name: ("[^"]*")\)',
                    part)
    name = "%s/%s" % (json.loads(head.group(2)), json.loads(head.group(3)))
    fields = {}
    for alias in re.findall(r"\b([nd]\d+):", part):
        kind = kinds.get("%s#%s" % (name, alias[1:]))
        wanted = (kind == "Discussion" if alias[0] == "d"
                  else kind in ("Issue", "PullRequest"))
        fields[alias] = {"__typename": kind} if wanted else None
        missing = missing or not wanted
    data[head.group(1)] = fields
print(json.dumps({"data": data}))
sys.exit(1 if missing else 0)
