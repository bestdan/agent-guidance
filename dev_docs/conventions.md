# Review and authoring conventions

How the reviewing and PR-authoring conventions are stored, delivered, and
enforced. This is the live description, and it states what to do without
sending the reader anywhere. The records under `decisions/` carry the reasoning
behind each choice and the evidence that would reopen it. They are cited where
they apply, and none has to be read to act on this file.

## Architecture

Three content files at the plugin root carry the rules. They are the content
layer, not the interface.

| File                         | Carries                                                                                  | Serves     |
| ---------------------------- | ---------------------------------------------------------------------------------------- | ---------- |
| `writing_about_code.md`      | the register for any prose about code: lead with the answer, evidence, naming, voice     | both verbs |
| `authoring_pull_requests.md` | what a PR adds: the body budget, the shape, body-matches-diff, template precedence       | authoring  |
| `reviewing.md`               | what a review checks, the blocking decoration, the conventional-comment label, anchoring | reviewing  |

Two skills sit on top, split by verb. `skills/authoring` fires at PR time and
reads the shared file then `authoring_pull_requests.md`; `skills/reviewing`
fires when a review starts and reads the shared file then `reviewing.md`.
Neither loads at session start, and neither reads the other verb's file. Keep
the split when adding a rule. A skill's content is charged to the context window
every time it fires. Each verb should pay for its half alone, so a review never
loads the PR-body grammar (`decisions/2026-09-12-two-skills-by-verb.md`).

Three carriers deliver the content, and none commits anything to a consumer
repo:

1. **The skills**, on Claude Code, from the installed plugin.
2. **co-review's assembled `<INPUT>`**, in `bestdan/workflow-skills`.
   `scripts/coreview-conventions.sh` resolves the installed plugin through
   `scripts/agent-guidance-dir.sh` and prints the paths of
   `writing_about_code.md` then `reviewing.md`. The dispatcher pastes those
   paths into the `cat` that assembles `<INPUT>`, so every reviewer reads
   rubric, then conventions, then requests, then diff.
3. **The Codex pointer.** A machine-local sync concatenates the installed
   plugin's `portable.md` into `~/.codex/AGENTS.md`, and the two
   `Rules` bullets in `portable.md` tell any harness without skills to read the
   files from the plugin root.

Carrier 2 is the load-bearing one for reviewing. It is the only carrier that
reads the files itself rather than instructing a model to read them, and the
only one that reaches all five external reviewers, four of which are cut off
from repo context by mechanism. Keep it failing soft and loud. Resolve the paths
once before dispatch, so the reviewer command tails stay byte-identical and the
exact-match allow rules still match. A missing installed copy exits `3`, and the
dispatcher drops the segment and records `conventions: not attached` on the run
summary. Exit `1` means `AGENT_GUIDANCE_DIR` is set but wrong, and it is
surfaced rather than swallowed
(`decisions/2026-09-12-co-review-carrier-is-the-assembled-file.md`).

`portable.md` also carries the two rules every session needs without loading a
skill: the PR title grammar in its `Git:` bullet, and `## Precedence`.

A fourth carrier shape exists, fires on a tool call rather than being offered to
the model, and has its own section below.

## Who resolves the plugin root

Carrier 3 names three files by filename alone, so something has to say which
directory holds them. `inject.sh` does it: the `## Provenance of this guidance`
section it appends to every payload names the directory it delivered from,
and `portable.md` defines the plugin root as that directory. Carriers 1 and 2
never need it — the skills expand `${CLAUDE_PLUGIN_ROOT}` and co-review pastes
absolute paths before dispatch.

That covers both hook registrations, `hooks/hooks.json` and `codex/hooks.json`.
It does not cover the other Codex route: the machine-local sync runs `cat` over
`portable.md` itself rather than the hook, so the generated `~/.codex/AGENTS.md`
carries no provenance section and no root. Closing that gap is a change on the
machine side, not here. Until it lands, the bullets fail loud rather than
silent: with no provenance section they say to ask for the path, not to write
without the conventions.

## Hooks

A `PreToolUse` hook is the carrier the harness fires itself. It fires on a tool
call, before the call runs, rather than at session start or when a model loads
a skill. Three are registered on it: `hooks/dev-docs-context.sh` names `dev_docs_layout.md` before a
write under `dev_docs/`, `hooks/gh-body-guard.sh` refuses a `gh` command
whose free-text flag would run a shell substitution, and
`hooks/prose-context.sh` reports a tracker key in a code comment a write adds
and, on a markdown write, quotes the insider-prose rule once a session and
reports a possible dangling reference.

Hooks whose trigger is in the reply text ride `Stop` instead. `hooks/copyable-command.sh` reports a `! <command>`
in the reply that just ended when the command will not survive a copy.
Its trigger is in the reply text, and no `PreToolUse` event sees that text.
`Stop` fires after the reply is on screen, so the hook cannot keep a bad command
from the user. It returns `decision: block`, the one output of a `Stop` hook that
reaches the agent, and the agent re-issues the command at once. It blocks once:
the forced turn carries `stop_hook_active: true`, and the hook stays quiet then
(`decisions/2026-09-25-handoff-command-check-rides-a-stop-hook/`).

The blocked reply stays on screen, so no `Stop` hook asks for it again. Every
block reason ends with `correction()` from `hooks/stop_turn.py`, which asks for a
short follow-up under one `Correction to the reply above` heading, holding only
the corrected items. In a scripted `claude -p` run it asks for the whole reply
instead, because the caller reads only the last message
(`decisions/2026-12-23-a-stop-hook-asks-for-a-correction-not-a-second-reply.md`).

`hooks/list-labels.sh` reports a reply in which a list number names
two items: two numbered lists that share a number, or a numbered list inside a
numbered item. It reuses the command-copy check's event and its block-once contract. Each `Stop`
hook reads the reply through `hooks/stop_turn.py`
(`decisions/2026-10-03-list-label-check-blocks-like-the-handoff-check.md`).

`hooks/link-refs.sh` links each PR, issue or ticket reference on screen as the
reply streams, on `MessageDisplay`. It rewrites only what is shown: the
transcript keeps the bare text. It links `owner/repo#NN`, unless the repo
part ends in a file extension such as `.md`, which makes it a path. It links
a bare `#NN` to the GitHub `origin` when the message names no other repo, and
a tracker key when `AGENT_GUIDANCE_TRACKER_URLS` gives its site. That variable is
machine-local, because a tracker host is private and this repo is public.

`hooks/bare-refs.sh` reports a PR, issue or ticket reference the reply left
without a link, outside code, quotes and links, that cannot be resolved from
the whole message. It rides the same event and block-once contract. Both resolve a
reference through `hooks/ref_links.py` and judge the same span, the turn's last
message, so a reference left bare on screen in that message is always blocked
on; earlier messages are not checked. One linked
before a later batch named another repo is blocked on too, since that link may
point at the wrong repo. It shares the tracker-key
pattern with the comment check in `hooks/prose-context.sh` through
`hooks/tracker_keys.py`, so the two cannot disagree about what a key is.

The same hook reports a GitHub reference that does not say whether it is an
issue or a PR, through `unkinded` in `hooks/ref_links.py`. GitHub numbers both
from one sequence, and a link still shows only the number, so linking does not
settle it. `link-refs.sh` puts the kind on screen before each such reference
whose kind one `gh` GraphQL call per batch finds, and caches what it finds.
`bare-refs.sh` reads only that cache: a reference it knows was shown with its
kind. A missing kind alone never blocks: it warns the user, and joins the
reason when the reply is blocked for a link anyway
(`decisions/2026-12-12-name-the-kind-on-screen-instead-of-re-issuing.md`). A reference counts as kinded when
the word right before it is a kind (`PR`, `issue`, `pull request`,
`discussion`, a plural, or a closing keyword such as `Closes`), or when it
follows a kinded one across a list join (a comma, `and` or `or`). A link counts
by its text, code spans in it included. The check reads prose and the lines of
a fence with no language or tagged `text` or `txt`, because a plain-text diagram is where a list of issues and PRs most often loses the
distinction. A fence tagged `console`, `log` or a language holds output copied
as it stands, and is skipped.

`hooks/handoff-inline.sh` reports a handoff pasted into the reply instead of
written to a file: a fenced block or blockquote of more than three lines that
addresses an agent picking up work. It rides the same event and block-once
contract. Its cue phrases are a judgment, and "A hook when the trigger is
mechanical; a skill when it is a judgment" below gives a judgment to a skill, so
the hook is a backstop behind the `agent-guidance:handoff` skill and the
`portable.md` bullet, not a replacement for them
(`decisions/2026-10-14-handoff-means-a-file.md`).

The route is Claude Code only, because Codex registers `SessionStart` alone. A
hook is therefore an upgrade on a route both harnesses have, never the only
route. The `dev_docs/` layout also reaches Codex, through the `Writing anything
under dev_docs/` bullet in `portable.md`. The `gh` rule reaches it as prose with
nothing behind it.

**A hook when the trigger is mechanical; a skill when it is a judgment.** A
path either has a `dev_docs` segment or it does not, and the harness can decide
that without the model. The guidance then arrives in front of the write, rather
than depending on the model to notice a bullet. Do not reach for a skill's
`paths:` front matter to express the same condition. The field is inert on a
skill a plugin ships. Where it works at all, it activates after the write, which
is the wrong side of the event
(`decisions/2026-09-16-conditional-guidance-rides-a-pretooluse-hook.md`).

**A hook carrying guidance advises; a hook enforcing a safety rule denies.**
The test is whether a reader could want the guarded behaviour. If yes, the rule
is guidance: return `additionalContext`, set no permission decision, and exit 0
on every path, including a payload the script cannot parse. Then a bug in the
script costs a missing pointer rather than a session that cannot write files.
The write that fixes a violation is not blocked alongside the violation
(`decisions/2026-09-16-dev-docs-hook-never-denies-the-write.md`). If no, return
`permissionDecision: deny` with a reason naming the safe spelling, and ship no
override marker. A marker is a way to request the one behaviour the rule exists
to prevent (`decisions/2026-09-19-a-safety-guard-denies-and-has-no-hatch.md`).
Name a remedy that does not expire. The `gh` guard names `--body-file` rather
than single-quoting, because a body is prose and will eventually contain an
apostrophe.

**A guidance hook names the file and stops.** It never inlines the content.
`dev_docs_layout.md` is about 4,200 tokens, and it is out of the always-on
payload because most sessions never need it. Inlining it one write at a time
reintroduces exactly that cost. A second copy also drifts, and
`scripts/dev-docs-layout.py` names the same file in its own failure output, so
one text has to be the text
(`decisions/2026-09-16-dev-docs-hook-emits-a-pointer.md`).

**A pointer is emitted once per session, not once per write.** The script writes
a zero-byte marker keyed on the payload's `session_id`, and speaks only when the
marker is absent. A plan that writes nine records then pays for the paragraph
once. The marker goes under the payload's `scratchpad_dir`, which the harness
cleans up with the session, and falls back to `/tmp/claude` when the field is
absent, as it was on 2.1.274. When the marker
directory cannot be written, emit anyway: repetition is a cheaper failure than
silence (`decisions/2026-09-16-dev-docs-pointer-fires-once-per-session.md`).

**Narrow the dispatch in two layers and keep both.** The handler's `if` field
decides whether the process starts, and the script's own test decides whether
it speaks. Measured on 2.1.274, three writes under `src/` produced three spawns
on the bare matcher and none with `if` set. The tested layer is what survives a
config edit, so the script still says nothing outside `dev_docs/` if the `if`
is dropped or loosened. Two details are easy to get wrong. The rule needs a
leading `**/`, because `Write(dev_docs/**)` anchors at the project root and
misses `packages/x/dev_docs/x.md`. The script tests path segments rather than a
substring, so editing `dev_docs_layout.md` at a repo root does not fire
(`decisions/2026-09-16-if-narrows-dispatch-and-the-script-tests-the-path.md`).

**An alternation in `if` matches nothing, and says so nowhere.** Register one
handler per tool under the same matcher, both running the same script.
`Write(**/dev_docs/**)|Edit(**/dev_docs/**)` is accepted, logs no parse error,
and produced zero spawns where `Write(**/dev_docs/**)` alone produced one. The
config reads as something a later editor would tidy back into one handler,
which is why the suite fails an alternation
(`decisions/2026-09-16-two-handlers-because-if-takes-one-rule.md`).

**Register on the tools the guidance is about.** The `dev_docs/` hook takes
`Write|Edit` and not `Read`. `Read` fires far more often, in browsing that will
not produce a file, and its first call would spend the session's single pointer
(`decisions/2026-09-16-dev-docs-hook-matches-write-and-edit-not-read.md`).

**When `if` cannot express the trigger, take the bare matcher and pay the cost
inside the script.** `if` matches a command prefix, and a dangerous `gh` call can carry
`gh` after `&&`, after `;`, inside a subshell, or behind a `cd`. Those are the
forms a session reaches for right after a simple one is refused. A guard that
holds on the easy case and misses them earns a trust it does not have. Register
on bare `Bash`, then exit early in the shell on two substring `case` tests
before `python3` starts. The ceiling on the cost is one short-lived shell per
Bash call; how often python starts behind it has not been measured. This is the
second hook shape in the repo, so a new hook picks a shape rather than copying
the nearest one
(`decisions/2026-09-19-the-body-guard-takes-the-bare-bash-matcher.md`).

**A hook's program is a `.py` file beside its wrapper, and the shell keeps the
prefilter and nothing else.** A `python3 -c` argument is parsed by nothing:
shellcheck sees one opaque string and a python checker sees no file to open, so
a truncated program is a hook that says nothing on every payload while exiting 0
as the never-block rule requires, which is indistinguishable from a hook with
nothing to say. Extracting does not make the failure louder, because the
redirect and the `exit 0` stay: a missing or unparsable file is just as quiet.
It makes the failure findable, by ruff in `scripts/run-tests.sh` and by a case
in each hook suite that compiles the file and names the line
(`decisions/2026-09-20-hook-python-lives-in-a-file-beside-the-shell.md`).

**A hook about what a write adds compares the new text to the old text
itself.** Neither payload hands it over: `Edit`'s `new_string` carries the
lines an edit quotes for context, and `Write`'s `content` is the whole file. So
take the old text from `old_string` on an `Edit` and from the file on disk on a
`Write`, and treat a line as added when its stripped text appears nowhere in
it. A missing file is an empty old text, so a new file is added in full. The
rule needs no diff and no git, which matters because a consumer repo may be
neither a repository nor tracked, and it gives up a comment that moves intact —
a missed finding, which is the direction a hook that advises can afford
(`decisions/2026-09-20-added-lines-are-the-new-text-minus-the-old.md`).

**A mechanical trigger stated in prose is wider than the thing it names.**
`[A-Z][A-Z0-9]*-\d+` is how `portable.md` describes a tracker key, and read
literally it is also `UTF-8`, `SHA-256`, `RFC-7231` and `Q1-2026`. The guard
narrows it — two letters minimum, letters only, and a list of prefixes that
name a standard rather than a tracker — and the narrowing is a snapshot that
will go stale. It goes stale toward silence, which is the same direction the
`gh` guard's shorthand table chose. Exclude prose formats by extension for the
same reason: a decision record cites a key as a matter of course, and markdown
gives every heading a bare `#`.

## Where a rule lives, and where its enforcement lives

**A convention's enforcement is built in the repo that owns the convention.**
For the conventions in this plugin, that is here. Which instrument depends on
when the rule has to fire. A check under `scripts/` serves a rule that a
finished tree can settle, which is what `prose-check.py` and
`dev-docs-layout.py` do. A `PreToolUse` handler serves one that has to catch
the work as it is written. The ticket-key prohibition is the second kind, and
two placements for it look tempting and are wrong. A guard in a machine's own
config reaches only the machines that config is installed on. These rules reach cloud containers, Codex sessions, and any machine carrying the
plugin without it. A check beside `scripts/prose-check.py` reads a finished
tree, and a repo's suite only ever sees that repo. It cannot catch a comment as
it is written, in whatever repo a session is working in. That handler is
`hooks/prose-context.sh`. A hook has a cost of
its own: every check added here runs in consumer repos that never asked for it.
The advise-never-deny shape above bounds that cost to a missing pointer
(`decisions/2026-09-19-comment-key-check-belongs-here.md`).

**Delivery decides which file states a rule, not subject matter.** `inject.sh`
injects `portable.md` and `portable-claude.md` at `SessionStart`, on every
machine and in every cloud container. `writing_about_code.md` is read on demand,
by the two skills and by co-review. So a rule that has to be in hand mid-task
goes in `portable.md` even when its subject belongs to the register file. Code
comments are the worked case. The register half is a `Code comments` section in
`writing_about_code.md`. A comment is prose written for a reader, and the rules
that make one good are the register's rules. The operative half stays in
`portable.md`: how much comment a change carries, and the ticket-key
prohibition, plus a pointer and no reworded copy
(`decisions/2026-09-19-code-comments-are-in-scope.md`).

**Where this guidance meets a repo's own conventions, the repo wins on the work
product.** Commit format, PR title and body shape, review style, code style and
test layout go to the repo's documented convention. Rules about the session's
own environment and workflow hold regardless of what the repo says, because a
repo has no standing over them. Those are worktree isolation, the sandbox, which
CLI tools to use, and a local task runner. The rule itself is `## Precedence` in
`portable.md`, and nothing enforces it: both instruction sets land in the same
context window and the model arbitrates
(`decisions/2026-09-12-repo-wins-on-work-product.md`).

## Checks

`scripts/prose-check.py` measures every tracked markdown file against two rules
from `writing_about_code.md`. `prose-check.test.sh` runs it over the
repository, so the em-dash cap fails CI: a paragraph with three or more
em-dashes is a failure. Sentence length prints a per-file rate and never
decides the exit code. Run the script by hand to re-measure either.

The asymmetry is deliberate and worth keeping. A paragraph is flagged at three
em-dashes rather than two. One dash is an interruption and so is a matched pair,
so three is the first count that exceeds one interruption. That charitable floor
is what makes a firing a finding rather than a prompt to disable the check. The
word cap stays reported because the corpus broke it in 30% of sentences when it
was measured. A check the corpus fails teaches everyone to ignore it
(`decisions/2026-09-13-em-dash-cap-blocks-sentence-length-reports.md`).

`ruff check` reads the python: the two checkers under `scripts/` and the three
hook programs under `hooks/`. `ruff.toml` pins the rule set, because without a
config in the repo ruff takes whichever one it finds above it and the check then
differs per machine. The selection is the pycodestyle-error and pyflakes set,
which is what a hook wanted a checker for: a syntax error and an undefined name
on a branch no test reaches. Formatting is not checked, and `ruff format` would
be its own decision.

All three checks run from `scripts/run-tests.sh` and as CI jobs of their own,
and the runner reports SKIP rather than a pass when a tool is absent locally. A
green run that checked less than it did yesterday, with nothing saying so, is
the failure that shape exists to prevent.

## Gotchas

**`agy` and `devin` never read stdin.** `agy` reads the file its pointer names;
bare `devin -p` on piped stdin panics, and an inline prompt suppresses the file.
Anything that must reach every reviewer goes into `<INPUT>` before dispatch.
The mistake to avoid is taking "stdin" in a design note literally and appending
to the pipe.

**`crush` does read stdin; a `NO INPUT` from it is not a stdin bug.** A
`NO INPUT` seen once during the design review raised the question. It did not
reproduce: `crush run` v0.92.0 reads stdin when it is a pipe or a regular file
and prepends the bytes plus `"\n\n"` to the prompt (`MaybePrependStdin`,
`internal/cmd/root.go:918` at tag v0.92.0); when stdin is a TTY, a socket, or a
character device it sends the prompt alone, silently. The Bash tool's inherited
stdin is a socket, so a dispatch that drops its `cat "<INPUT>" |` prefix
delivers nothing. Diagnose with `prompt_len` in `crush --cwd "<NEUTRAL>" logs`:
pointer length alone means no pipe, pointer plus 2 means an empty pipe, a
full-sized value means the model failed. The evidence is in
`workflow-skills/skills/co-review/reviewers/crush.md`.

**A skill firing is not guaranteed, and each verb has a different backstop.**
Reviewing is backed by the co-review carrier, which reads the files directly.
Authoring is backed by the title grammar in `portable.md`'s `Git:` bullet, which
every session carries whether or not the skill fires. That makes the grammar's
home load-bearing: `skills/authoring/SKILL.md` and `authoring_pull_requests.md`
cite the `Git:` bullet and restate none of it, so moving the grammar out of
`portable.md` removes the authoring backstop and leaves both files pointing at
nothing.

**A commit on `main` is not an install.** Every carrier reads the installed
plugin: the skills through `${CLAUDE_PLUGIN_ROOT}`, co-review through the
resolver, Codex through the machine-local sync. A machine stays on its old copy until
`claude plugin update agent-guidance@agent-guidance` runs, and an installed copy
older than the convention files makes the resolver report nothing to attach.
`skills/plugin-delivery` carries why a release stalls and how to tell which
commit a session loaded.

**When moving a rule out of a machine's own instructions, add it here first.**
The Codex carrier and those instructions both route to the installed plugin, so
a deletion that lands before the plugin addition is installed leaves a gap on
every machine. Add here, install, then delete there.

## The publication line

This repo is public. New and live text in it never names a private repo, and never points at
a path, script, issue or PR inside one. A public reader cannot follow such a
pointer, and the name alone announces that the private repo exists. Where a
rule's enforcement or steps live in a private repo, state the rule alone. Code
comments and strings a script emits are text too. A public repo, such as
`bestdan/workflow-skills`, may be named and linked; check with
`gh repo view <owner>/<repo> --json visibility` before naming one. The
describe-a-mechanism bullet in `portable.md` carries the same exception for
its own pointers. A dated record under `decisions/` or `research/` that names
a private repo gets the name replaced with a description of it, the one edit
those directories' READMEs allow a record
(`decisions/2026-10-15-a-public-repo-names-no-private-repo.md`).

The draft-versus-ready rule for PRs is the worked case. The rule is in
`portable.md`: read the owner from the `origin` remote, apply the rule you have
for that owner, and treat an owner with no rule as an ask, never a guess. The
owner table that supplies those rules stays in the machine-local instructions,
because it names where the author works and which repos are kept private. The
plugin's rule works without it: every owner the table does not name falls
through to "ask", which is the safe answer.

## Why the GitHub Copilot review path was dropped

An earlier version of the design generated a delimited block into each
consumer's `.github/copilot-instructions.md`, synced by a scheduled reusable
workflow, so GitHub Copilot code review would enforce the same conventions. It
was dropped because it was the only piece that needed write access to consumer
repos, and it bought exactly one consumer. Each caller workflow needed
`permissions: contents: write, pull-requests: write` plus the repo or org
setting "Allow GitHub Actions to create and approve pull requests", which is
off by default and cannot be set from a workflow file; when that toggle is
missed the scheduled job produces no PR and no signal. On work repos both gates
are org-controlled, and a committed `copilot-instructions.md` changes how
Copilot reviews everyone's PRs in a shared repo, which is a team decision.
Dropping it also dropped the per-repo pattern map, whose only consumer was the
generator; the rule it served survives in `reviewing.md` as "check the change
against the repo's documented patterns". The research on what Copilot reads,
kept because it is the expensive part to redo, is in the design record's
"Considered and dropped" section.
