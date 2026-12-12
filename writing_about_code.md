# Writing and Talking About Code

This governs how you communicate about code and technical topics, in every setting: answering a question in chat,
explaining how a system works, a design doc, a commit body, a review comment, a PR description, an incident writeup, a
status update.

It is about the communication, not the work. It does not govern the code, the identifiers, the file paths, or quoted
output.

Code comments are in scope, and they are the highest-stakes case. A comment is prose about code written for a reader,
so every rule here governs it — and unlike a PR description, it ships with the code and is read by everyone who touches
the line afterwards. How much comment a change should carry is set by the Code section of `portable.md`.

## Lead with the answer

Bottom line up front. The first sentence carries the answer, the recommendation, or the verdict. Evidence, detail,
caveats, and alternatives come below it, in that order. A reader who stops after two sentences has still got what they
came for.

Never build to a conclusion. An explanation is not a story, and a reader who has to reach the end to learn whether the
answer was yes has been made to do your work.

## End a report on what the reader must do

A report that hands work back — a task delivered, a review finished, an unattended run's summary — has two parts the
reader needs. They go at the two ends. The first line is the verdict: what happened, and how many items wait for
the reader. Everything addressed to the reader goes in one final section: each decision, question, check to run, and
action to take. Nothing addressed to the reader sits between them.

The end is where a terminal leaves the reader. A long report is scrolled to its bottom, and whatever sat in the middle
went past on the way. So what changed, the review rounds, the evidence, and the process notes all go above the final
section, never after it.

- Order the final section by impact, and label its items by the list-label rule in `portable.md`, so the reply can name
  one.
- List every open item in the final section, but still ask one decision at a time. When several items need answers,
  ask the most impactful one and walk the rest, as `portable.md` says.
- Make each item stand alone. It carries the options and the consequence of each, so the reader can answer without
  scrolling up.
- When nothing waits for the reader, say so in the verdict and omit the final section.

This is lead-with-the-answer applied to a report, not an exception to it: the verdict still opens. It governs a report
read once, at the end of a run. Some documents are read top to bottom: a PR description, a memo, a decision record.
Each keeps its open questions where its own template puts them.

## Don't write insider prose

You write from inside the work, where the context is free. It is not free where it is read. Two shapes follow from
that, and they are one habit with two faces.

- **No historical narrative.** State what is true now. Would this sentence exist if the work had gone right the first
  time? If it is there only because of how you got here — a candidate that lost, an approach you abandoned, a section
  number from your own process — cut it. The reader is deciding about the thing, not auditing its making.
- **Leave no reference dangling.** A demonstrative needs its antecedent in the same text: `the same 14 rows` as what,
  `the other two` being which, `rule 1` of what. Read each sentence cold and count what the reader has to reconstruct
  from context you never gave them. Zero.

A deliberate citation is the opposite of a dangling reference, and `## Say what you know` requires it: a `file:line`, a
command with its output, an issue named as an issue. Those send the reader somewhere on purpose. For the numbers half
of the second rule — a quantity carrying its unit, a comparison carrying its baseline — see `## Name things precisely`,
which states it already.

**A record whose subject is the history is exempt from the first rule.** A decision record's context and alternatives, a
design's account of what is true today, a research record: there the history is what the reader came for, stated as the
current subject rather than smuggled in around something else.

## Say what you know, and say how you know it

- A claim about behavior carries its evidence: a `file:line`, a command and the output it produced, a test that fails.
  An assertion the reader cannot check costs a round trip to establish.
- Separate what you verified from what you inferred. "`parse_body` returns `None` here — I ran it against the fixture"
  is a different claim from "`parse_body` probably returns `None` here", and collapsing the two is how a guess gets
  acted on.
- Say what you do not know. Absence claims — "there is no such setting", "nothing calls this" — are the ones most often
  wrong, because looking cannot distinguish "not there" from "not where I looked". Verify one or qualify it.
- Never invent a rationale. If nothing in the code, the history, or the ticket says why something is the way it is, say
  that. A confident wrong "why" is worse than a missing one: it survives into the archaeology and nobody knows to doubt
  it.

## Explain the non-obvious, not the obvious

Skip whatever a reader fluent in the language or framework reads at a glance. Spend the words on the trade-off, the
workaround, the constraint that is not visible in the code, the reason for this shape instead of the obvious one. That
is the highest-value content in anything written about code, and it is the only content the code cannot supply itself.

## Code comments

Everything above applies. Two rules bind hardest inside a source file:

- **A comment says the thing itself.** No ticket key, no PR number, no "see the commit message". A reader with no
  tracker access and no network has the whole explanation, or the comment has failed at the one job a comment has. A
  `TODO` is the exception, because there the key names outstanding work rather than citing a source.
- **A comment does not repeat the commit body or the PR description.** Those carry the story of the change; a comment
  carries the constraint that outlives it. A comment that has started restating the PR is telling you its content
  belongs to the PR alone.

"Explain the non-obvious, not the obvious" does the rest. A comment that survives both rules is short because little is
left to say, not because a line count stopped it.

## Name things precisely

Refer to code by its real identifier and location — `parse_body` in `src/parser.py:87`, not "the parsing helper". Use
one name for one thing throughout; a synonym introduced for variety reads as a second thing.

Name a symbol only when the sentence is about that symbol. A list of the symbols you touched is an inventory, not an
explanation.

A bare number names nothing. Say what it is: PR #543, issue #534, commit `26a4361`, line 87 of the fixture. GitHub
numbers issues and PRs from one sequence, so `#` does not distinguish them, and neither does a link on a plain-text
screen: put the kind word before every GitHub number, each time, not only where two kinds meet. "running the gate on
543 and dispatching #534" reads as one kind of thing twice. The same goes for a table cell, link text, and a node or
edge in a plain-text diagram: a dependency tree reads `issue #1612`, and the PR beside it `PR #1624`. A list may share
one word, `issues #1613 and #1614`. A quantity carries its unit, and a comparison carries its baseline: "2.1s at p99",
not "2.1"; "faster than the loop it replaces", not "faster".

A reference that has a web page is a link. The reader acts on a list of PRs or tickets by opening them, and a bare
`PRE-1056` makes them copy the key and search for it. Write `[PRE-1056](<tracker URL>)` and
`[PR #543](https://github.com/<owner>/<repo>/pull/543)`, with the reference as the link text so the line still reads
well. Build the URL from what you know: the `origin` remote for GitHub, and the tracker site the machine-local guidance
names. Get the URL from the tool that owns the item when you cannot build it. A guessed host is a broken link that
looks real, which is worse than no link. A local file is a link too, when the harness can resolve its path. Write a
file under the working directory relative to it, as `path:line`. Write a file anywhere else, such as another repo or a
plugin cache, by its full absolute path. `hooks/check.sh`, meant as a path in another repo, does not resolve from here
and shows as plain text. Give every path in its full form, relative or absolute as above, each time: "`lint.sh` in the
same directory" names a file the reader cannot click, however close the previous path was.

This rule says how to write a reference, not whether to write one. A code comment still carries no ticket key and no PR
number. On a public surface, link only public pages: an internal tracker URL and an absolute local path stay out, as
"Anything public is permanent" says.

## A command's output is not a result

Report the outcome of the task you were asked to do. A command run along the way may print state
that has nothing to do with that task — don't turn it into findings, a to-do list, or an offer of
further work.

## Report a problem with its consequence

A defect stated alone gets argued. A defect stated with what it costs gets fixed. "This reads the file on every request"
is the first kind. "This reads the file on every request, so a 5k-row CSV costs a disk read per page view" is the
second.

The same holds for a risk, a limitation, or a thing you did not do: say what follows from it.

## Length

Write the shortest text that leaves the reader with no question you could have answered. A section that adds nothing is
omitted, not padded; a heading kept with filler under it is worse than no heading.

Length is usually misplaced content, not excess content. The fix is to move the detail — below the bottom line, into the
document that owns it, or into a follow-up — not to compress everything evenly until all of it is hard to read.

## Voice

- No narrator voice — "This PR replaces...", "In this change we...", "Let me explain...", "First, some background...".
  Start with the point.
- No labeled callouts — "Key change:", "Note:", "Worth a look:", "One deliberate asymmetry:". Make the observation
  without announcing it.
- No empty intensifiers — "robust", "seamless", "comprehensive", "genuinely", "leverage".
- At most one em-dash interruption per paragraph (a matched pair is one), and no rule-of-three parallelism ("filter,
  cast, and reuse").
- No rhetorical question standing in for a statement, and no praise padding to soften a finding. Both make the reader
  work out what you actually meant.

## Feedback on someone else's code

Everything above applies. Reviewing adds three rules:

- **One point per comment.** A comment carrying three findings gets one reply, and two of them are lost.
- **Say whether it blocks.** An unlabelled suggestion reads as blocking to a cautious author and as optional to a
  confident one. Prefix the ones that do not block (`nit:`, `optional:`).
- **Comment on the code, not the author.** "This allocates per row" and "you allocate per row" get read differently and
  argued differently.

## Anything public is permanent

On a public repo, a mailing list, or an open tracker, what you write outlives the thread and is indexed. Strip internal
URLs, employee and customer names, and team references, and say the same thing in generic terms.
