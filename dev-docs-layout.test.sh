#!/usr/bin/env bash
# Tests scripts/dev-docs-layout.py, and runs it over this repo's own dev_docs/.
# Run: bash dev-docs-layout.test.sh
#
# The checker is the enforcement half of dev_docs_layout.md. Each fixture pins
# one rule at its boundary, because a layout check that fires on legitimate
# content (a README's template, an ignored plan directory, Finder noise) is one
# people learn to ignore, and one that misses a violation is green while
# checking nothing. The last case runs the checker over this repository, so a
# file added under dev_docs/ that breaks the layout fails this suite.

set -uo pipefail

# shellcheck source=scripts/test_prelude.sh
. "$(dirname "${BASH_SOURCE[0]}")/scripts/test_prelude.sh"

self="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
check_py="$self/scripts/dev-docs-layout.py"
work="$(make_workdir dev-docs-layout-test)"
trap 'rm -rf "$work"' EXIT
fail=0

check() {
  local desc=$1 want=$2 got=$3
  if [ "$want" = "$got" ]; then
    printf 'ok   %s\n' "$desc"
  else
    printf 'FAIL %s (want %s, got %s)\n' "$desc" "$want" "$got"
    fail=1
  fi
}

# fixture NAME: a fresh ROOT with an empty dev_docs/; echoes the root. The
# fixtures are not git repositories, so the checker walks the filesystem; the
# git-mode cases below build a repository on purpose.
fixture() {
  local root="$work/$1"
  mkdir -p "$root/dev_docs"
  printf '%s\n' "$root"
}

# verdict ROOT: runs the checker on ROOT, keeps its output beside the fixture,
# echoes the exit status.
verdict() {
  python3 "$check_py" "$1" > "$1.out" 2>&1
  echo $?
}

# record DIR NAME CREATED [BODY]: writes a record file with front matter.
record() {
  local dir=$1 name=$2 created=$3 body=${4:-} status=''
  # A decision or a design carries a status, which check_record_body requires,
  # so each fixture gets the starting one for its directory unless the body
  # supplies its own front matter.
  case "$dir" in
    */decisions | */decisions/*) status='status: accepted\n' ;;
    */designs | */designs/*) status='status: proposed\n' ;;
  esac
  mkdir -p "$dir"
  printf -- "---\ncreated: %s\n${status}---\n\n# Title\n\n%s\n" "$created" "$body" > "$dir/$name"
}

# raw FILE CONTENT: writes CONTENT, interpreting backslash escapes (printf
# %b), to FILE. CONTENT is an argument, not the format, so a `%` in it is kept.
raw() {
  mkdir -p "$(dirname "$1")"
  printf -- '%b' "$2" > "$1"
}

# --- 0. nothing to check, and the usage contract ---
empty="$work/empty"
mkdir -p "$empty"
check "a root with no dev_docs/ passes" 0 "$(verdict "$empty")"
python3 "$check_py" --help > /dev/null 2>&1
check "--help exits 0" 0 $?
python3 "$check_py" "$empty" "$empty" > /dev/null 2>&1
check "two positional arguments exit 2, not a passing 0" 2 $?

# --- 1. dev_docs/tasks/ contents ---
fx="$(fixture tasks-ok)"
mkdir -p "$fx/dev_docs/tasks/foo_plan"
: > "$fx/dev_docs/tasks/.task-config.yml"
: > "$fx/dev_docs/tasks/.task-config.local.yml"
: > "$fx/dev_docs/tasks/fix-the-thing.md"
: > "$fx/dev_docs/tasks/.DS_Store"
check "config files, a _plan/ directory, a flat card, and Finder noise pass" 0 "$(verdict "$fx")"

# A harness writes its working directory into whatever cwd it was launched
# from, so .claude/ appears under tasks/ without anyone authoring it there.
# The set of such tools is open, so the rule is the leading dot rather than the
# name — the .DS_Store above is the same rule, not a separate exemption.
# The directory carries a file, because an empty one passes whatever the
# checker does: check 1 skips the entry and the other checks find nothing to
# read. A checkbox is what catches check 2 descending into it.
fx="$(fixture tasks-harness-dir)"
mkdir -p "$fx/dev_docs/tasks/foo_plan" "$fx/dev_docs/tasks/.claude/.cc-writes"
printf -- '- [ ] pending write\n' > "$fx/dev_docs/tasks/.claude/.cc-writes/log.md"
check "a harness's dot-directory under tasks/ passes" 0 "$(verdict "$fx")"

# The other half of that rule: the config is RECOGNISED, not merely tolerated,
# so a near miss is reported rather than swallowed by the dot skip.
fx="$(fixture tasks-config-near-miss)"
mkdir -p "$fx/dev_docs/tasks"
: > "$fx/dev_docs/tasks/.task-config.yaml"
check "a .task-config file with the wrong extension still fails" 1 "$(verdict "$fx")"

fx="$(fixture tasks-stray-dir)"
mkdir -p "$fx/dev_docs/tasks/notes"
check "a non-_plan directory under tasks/ fails" 1 "$(verdict "$fx")"

fx="$(fixture tasks-stray-file)"
mkdir -p "$fx/dev_docs/tasks"
: > "$fx/dev_docs/tasks/notes.txt"
check "a non-markdown file loose under tasks/ fails" 1 "$(verdict "$fx")"

# --- 2. unchecked checkboxes ---
fx="$(fixture checkbox)"
printf -- '- [ ] todo item\n' > "$fx/dev_docs/notes.md"
check "a line-start checkbox in a live file fails" 1 "$(verdict "$fx")"
check "the failure names the file and line" ok \
  "$(grep -q 'dev_docs/notes.md: line 1:' "$fx.out" && echo ok || echo missing)"

fx="$(fixture checkbox-plan)"
mkdir -p "$fx/dev_docs/tasks/foo_plan"
printf -- '- [ ] todo item\n' > "$fx/dev_docs/tasks/foo_plan/foo_task_1.md"
check "a checkbox inside a _plan/ directory passes" 0 "$(verdict "$fx")"

fx="$(fixture checkbox-inline)"
printf 'The syntax is a literal `- [ ] item` inside backticks.\n' > "$fx/dev_docs/notes.md"
check "a mid-line checkbox does not count" 0 "$(verdict "$fx")"

fx="$(fixture checkbox-fenced)"
printf 'Template:\n\n```markdown\n- [ ] step one\n```\n\n~~~\n- [ ] step two\n~~~\n' > "$fx/dev_docs/notes.md"
check "a checkbox inside a fenced code block does not count" 0 "$(verdict "$fx")"

fx="$(fixture checkbox-fence-mismatch)"
printf '~~~\n```\n~~~\n- [ ] after the fence\n' > "$fx/dev_docs/notes.md"
check "a fence closes only with its own marker" 1 "$(verdict "$fx")"

# --- 3. record directories ---
fx="$(fixture records-ok)"
record "$fx/dev_docs/decisions" 2026-09-13-a-choice.md 2026-09-13 '## Revisit when'
record "$fx/dev_docs/designs" 2026-09-13-a-change.md 2026-09-13
record "$fx/dev_docs/research" 2026-09-13-a-survey.md 2026-09-13
record "$fx/dev_docs/papercuts_reports" 2026-09-13-triage.md 2026-09-13
: > "$fx/dev_docs/decisions/README.md"
mkdir -p "$fx/dev_docs/research/spike/questions"
printf -- '- [ ] open question\n' > "$fx/dev_docs/research/spike/questions/q1.md"
printf 'anything\n' > "$fx/dev_docs/research/spike/ledger.yml"
check "dated records, READMEs, and a research-spike subtree pass" 0 "$(verdict "$fx")"

fx="$(fixture records-undated)"
record "$fx/dev_docs/designs" a-change.md 2026-09-13
check "an undated file in a record directory fails" 1 "$(verdict "$fx")"

fx="$(fixture records-suffix-date)"
record "$fx/dev_docs/papercuts_reports" triage_2026-09-13.md 2026-09-13
check "a suffix date fails" 1 "$(verdict "$fx")"

fx="$(fixture records-snake)"
record "$fx/dev_docs/designs" 2026-09-13-a_change.md 2026-09-13
check "a snake_case slug fails" 1 "$(verdict "$fx")"

fx="$(fixture records-bad-date)"
record "$fx/dev_docs/designs" 2026-13-40-a-change.md 2026-13-40
check "a date that is not a calendar date fails" 1 "$(verdict "$fx")"

fx="$(fixture records-nested)"
record "$fx/dev_docs/designs/old" 2026-09-13-a-change.md 2026-09-13
check "an undated subdirectory outside research/ fails" 1 "$(verdict "$fx")"

# --- 3a. routines/: a directory of live files, not records ---
fx="$(fixture routines-ok)"
mkdir -p "$fx/dev_docs/routines"
printf '# Nightly tidy-up\n\nSee [the README](README.md).\n' > "$fx/dev_docs/routines/nightly-tidy-up.md"
: > "$fx/dev_docs/routines/README.md"
check "an undated runbook and a README in routines/ pass" 0 "$(verdict "$fx")"
python3 "$check_py" --write-index "$fx" > "$fx.write.out" 2>&1
check "--write-index writes no INDEX.md in routines/" missing \
  "$([ -f "$fx/dev_docs/routines/INDEX.md" ] && echo present || echo missing)"

fx="$(fixture routines-dated)"
record "$fx/dev_docs/routines" 2026-09-13-nightly-tidy-up.md 2026-09-13
check "a dated record in routines/ fails" 1 "$(verdict "$fx")"

fx="$(fixture routines-snake)"
mkdir -p "$fx/dev_docs/routines"
: > "$fx/dev_docs/routines/nightly_tidy_up.md"
check "a snake_case name in routines/ fails" 1 "$(verdict "$fx")"

fx="$(fixture routines-nested)"
mkdir -p "$fx/dev_docs/routines/nightly"
: > "$fx/dev_docs/routines/nightly/tidy-up.md"
check "a subdirectory of routines/ fails" 1 "$(verdict "$fx")"

fx="$(fixture routines-broken-link)"
mkdir -p "$fx/dev_docs/routines"
printf 'See [testing](testing.md).\n' > "$fx/dev_docs/routines/nightly-tidy-up.md"
check "a broken link in routines/ fails" 1 "$(verdict "$fx")"

# --- 3b. record bundles: a dated directory carrying the record's artifacts ---
# The shape exists so a research or design session's throwaway scripts have a
# home that is not the repo's runtime scripts/ directory. The date on the
# directory is what freezes the artifacts with the prose, and under research/
# it is also what tells a bundle from a research-spike project.
fx="$(fixture bundle-ok)"
record "$fx/dev_docs/research/2026-09-13-a-survey" README.md 2026-09-13
mkdir -p "$fx/dev_docs/research/2026-09-13-a-survey/references/raw"
printf 'print(1)\n' > "$fx/dev_docs/research/2026-09-13-a-survey/references/probe.py"
printf 'n,ms\n1,2\n' > "$fx/dev_docs/research/2026-09-13-a-survey/references/raw/run-1.csv"
record "$fx/dev_docs/designs/2026-09-13-a-change" README.md 2026-09-13
mkdir -p "$fx/dev_docs/designs/2026-09-13-a-change/references"
: > "$fx/dev_docs/designs/2026-09-13-a-change/references/bench.sh"
check "a bundle with README.md and a nested references/ tree passes" 0 "$(verdict "$fx")"

fx="$(fixture bundle-anything-in-references)"
record "$fx/dev_docs/research/2026-09-13-a-survey" README.md 2026-09-13
mkdir -p "$fx/dev_docs/research/2026-09-13-a-survey/references"
printf -- '- [ ] a checkbox in a captured note\n' \
  > "$fx/dev_docs/research/2026-09-13-a-survey/references/capture.md"
: > "$fx/dev_docs/research/2026-09-13-a-survey/references/Undated_Thing.TXT"
check "references/ is not inspected: any name, any suffix, checkboxes and all" 0 "$(verdict "$fx")"

fx="$(fixture bundle-readme-only)"
record "$fx/dev_docs/research/2026-09-13-a-survey" README.md 2026-09-13
check "a bundle with no artifacts passes; their absence is not observable" 0 "$(verdict "$fx")"
# Deliberate, and pinned so nobody tightens it later. An empty references/ is
# invisible in both listing modes -- git tracks no empty directory and the walk
# collects filenames -- so the only implementable rule is "has at least one
# artifact git sees", which fails a bundle whose captures are gitignored and one
# mid-conversion. Review owns "this should have been a flat file".

fx="$(fixture bundle-beside-flat)"
record "$fx/dev_docs/research" 2026-09-13-a-survey.md 2026-09-13
record "$fx/dev_docs/research/2026-09-13-a-survey" README.md 2026-09-13
mkdir -p "$fx/dev_docs/research/2026-09-13-a-survey/references"
: > "$fx/dev_docs/research/2026-09-13-a-survey/references/probe.py"
check "a flat record beside a bundle of the same name fails" 1 "$(verdict "$fx")"
check "the failure names the flat file" ok \
  "$(grep -q 'also exists as 2026-09-13-a-survey.md' "$fx.out" && echo ok || echo missing)"

fx="$(fixture bundle-flat-other-dir)"
record "$fx/dev_docs/research" 2026-09-13-a-survey.md 2026-09-13
record "$fx/dev_docs/designs/2026-09-13-a-survey" README.md 2026-09-13
mkdir -p "$fx/dev_docs/designs/2026-09-13-a-survey/references"
: > "$fx/dev_docs/designs/2026-09-13-a-survey/references/probe.py"
check "the same stem in two directories is two records, not a collision" 0 "$(verdict "$fx")"

fx="$(fixture bundle-no-record)"
mkdir -p "$fx/dev_docs/research/2026-09-13-a-survey/references"
: > "$fx/dev_docs/research/2026-09-13-a-survey/references/probe.py"
check "artifacts with no README.md record fail" 1 "$(verdict "$fx")"

fx="$(fixture bundle-loose-file)"
record "$fx/dev_docs/research/2026-09-13-a-survey" README.md 2026-09-13
: > "$fx/dev_docs/research/2026-09-13-a-survey/probe.py"
check "a file loose in a bundle, outside references/, fails" 1 "$(verdict "$fx")"

fx="$(fixture bundle-other-subdir)"
record "$fx/dev_docs/research/2026-09-13-a-survey" README.md 2026-09-13
mkdir -p "$fx/dev_docs/research/2026-09-13-a-survey/scripts"
: > "$fx/dev_docs/research/2026-09-13-a-survey/scripts/probe.py"
check "a subdirectory of a bundle other than references/ fails" 1 "$(verdict "$fx")"

fx="$(fixture bundle-created-mismatch)"
record "$fx/dev_docs/decisions/2026-09-13-a-choice" README.md 2026-09-12 '## Revisit when'
check "a bundle README's created must match the directory's date" 1 "$(verdict "$fx")"

fx="$(fixture bundle-decision-no-revisit)"
record "$fx/dev_docs/decisions/2026-09-13-a-choice" README.md 2026-09-13 '## Consequences'
check "a decision bundle without a Revisit when section fails" 1 "$(verdict "$fx")"

fx="$(fixture bundle-vs-spike)"
record "$fx/dev_docs/research/2026-09-13-a-survey" README.md 2026-09-13
mkdir -p "$fx/dev_docs/research/spike/tracks/one"
printf -- '- [ ] open question\n' > "$fx/dev_docs/research/spike/tracks/one/questions.md"
: > "$fx/dev_docs/research/spike/LEDGER.md"
check "a dated bundle and an undated spike project coexist under research/" 0 "$(verdict "$fx")"

fx="$(fixture spike-still-skipped)"
mkdir -p "$fx/dev_docs/research/spike"
printf 'anything\n' > "$fx/dev_docs/research/spike/Not_A_Record.yml"
check "an undated research subdirectory is still the spike skill's to validate" 0 "$(verdict "$fx")"

# --- 4. created matches the filename date ---
fx="$(fixture created-mismatch)"
record "$fx/dev_docs/research" 2026-09-13-a-survey.md 2026-09-12
check "a created that differs from the filename date fails" 1 "$(verdict "$fx")"
check "the failure names both dates" ok \
  "$(grep -q "created: 2026-09-12 does not match the record's date 2026-09-13" "$fx.out" && echo ok || echo missing)"

fx="$(fixture created-missing)"
mkdir -p "$fx/dev_docs/research"
printf '# No front matter\n' > "$fx/dev_docs/research/2026-09-13-a-survey.md"
check "a record with no front matter fails" 1 "$(verdict "$fx")"

fx="$(fixture created-quoted)"
mkdir -p "$fx/dev_docs/research"
printf -- '---\ncreated: "2026-09-13"\nquestion: "why?"\n---\n\n# A survey\n' > "$fx/dev_docs/research/2026-09-13-a-survey.md"
check "a quoted created value is read" 0 "$(verdict "$fx")"

# --- 5. a decision has a Revisit when section ---
fx="$(fixture decision-no-revisit)"
record "$fx/dev_docs/decisions" 2026-09-13-a-choice.md 2026-09-13 '## Consequences'
check "a decision without a Revisit when section fails" 1 "$(verdict "$fx")"

fx="$(fixture design-no-revisit)"
record "$fx/dev_docs/designs" 2026-09-13-a-change.md 2026-09-13 '## Consequences'
check "a design without one passes; the rule is for decisions" 0 "$(verdict "$fx")"

# --- 6. every violation names the convention ---
fx="$(fixture names-convention)"
record "$fx/dev_docs/designs" a-change.md 2026-09-13
verdict "$fx" > /dev/null
check "the failure output names dev_docs_layout.md" ok \
  "$(grep -q 'dev_docs_layout.md' "$fx.out" && echo ok || echo missing)"

# --- 7. inside a repository, .gitignore decides what is checked ---
# A skill's ignored config directory and a locally ignored plan are legitimate
# content that git never sees; the checker must agree with CI about them.
fx="$(fixture git-ignored)"
git -C "$fx" init -q
printf 'dev_docs/co-review/\ndev_docs/tasks/*\n!dev_docs/tasks/.task-config.yml\n' > "$fx/.gitignore"
mkdir -p "$fx/dev_docs/co-review" "$fx/dev_docs/tasks/foo_plan"
: > "$fx/dev_docs/co-review/.co-review.yml"
: > "$fx/dev_docs/tasks/.task-config.yml"
record "$fx/dev_docs/decisions" 2026-09-13-a-choice.md 2026-09-13 '## Revisit when'
check "ignored skill config and an ignored plan pass in a repository" 0 "$(verdict "$fx")"

fx="$(fixture git-untracked)"
git -C "$fx" init -q
record "$fx/dev_docs/designs" a-change.md 2026-09-13
check "an untracked, unignored violation still fails in a repository" 1 "$(verdict "$fx")"

fx="$(fixture git-ignored-tasks-stray)"
git -C "$fx" init -q
printf 'dev_docs/tasks/*\n' > "$fx/.gitignore"
mkdir -p "$fx/dev_docs/tasks/notes"
check "the tasks/ rule reads the filesystem even when tasks/ is ignored" 1 "$(verdict "$fx")"

# --- 8. a monorepo package's dev_docs/ ---
# One call at the repository root has to cover every package, or a package added
# after the suite was written goes unchecked. So the checker finds them itself,
# and the rules it applies there are the root's minus the root-only entries.
fx="$(fixture package-ok)"
record "$fx/packages/core/dev_docs/decisions" 2026-09-13-a-choice.md 2026-09-13 '## Revisit when'
printf 'See the root copy.\n' > "$fx/packages/core/dev_docs/decisions/README.md"
printf '# Tax layer\n' > "$fx/packages/core/dev_docs/tax-layer.md"
check "a package dev_docs/ laid out like the root passes" 0 "$(verdict "$fx")"

fx="$(fixture package-violation)"
record "$fx/packages/core/dev_docs/designs" a-change.md 2026-09-13
check "a violation in a package dev_docs/ fails" 1 "$(verdict "$fx")"
check "the failure names the path from the repository root" ok \
  "$(grep -q '^packages/core/dev_docs/designs/a-change.md: ' "$fx.out" && echo ok || echo missing)"

fx="$(fixture package-no-root)"
rm -r "$fx/dev_docs"
record "$fx/packages/core/dev_docs/designs" a-change.md 2026-09-13
check "packages are checked when the root has no dev_docs/" 1 "$(verdict "$fx")"

fx="$(fixture package-tasks)"
mkdir -p "$fx/packages/core/dev_docs/tasks/foo_plan"
: > "$fx/packages/core/dev_docs/tasks/.task-config.yml"
: > "$fx/packages/core/dev_docs/notes.md"
check "tasks/ in a package fails; its tooling resolves one location" 1 "$(verdict "$fx")"
check "the failure names the package's tasks/" ok \
  "$(grep -q '^packages/core/dev_docs/tasks: ' "$fx.out" && echo ok || echo missing)"

fx="$(fixture package-handoffs)"
record "$fx/packages/core/dev_docs/.handoffs" 2026-09-13-a-note.md 2026-09-13
check ".handoffs/ in a package fails" 1 "$(verdict "$fx")"

# A dev_docs/ below another one is part of the outer tree, not a second
# package: the outer tree's rules judge it, so it fails as an undated
# subdirectory of a record directory, and only once.
fx="$(fixture package-nested-in-dev-docs)"
record "$fx/dev_docs/designs/dev_docs/designs" 2026-09-13-a-change.md 2026-09-13
check "a dev_docs/ inside a dev_docs/ is not a package" 1 "$(verdict "$fx")"
check "it is reported once, as the outer tree's content" 1 \
  "$(grep -c 'dev_docs/designs/dev_docs' "$fx.out")"

fx="$(fixture package-dot-dir)"
record "$fx/.claude/worktrees/x/dev_docs/designs" a-change.md 2026-09-13
check "a dev_docs/ under a dot-directory is not a package" 0 "$(verdict "$fx")"

# In a repository, git's view decides discovery as it decides everything else,
# and the root-only rule reads the filesystem as check 1 does.
fx="$(fixture package-git)"
git -C "$fx" init -q
printf 'packages/core/dev_docs/drafts/\n' > "$fx/.gitignore"
mkdir -p "$fx/packages/core/dev_docs/drafts"
printf -- '- [ ] unchecked\n' > "$fx/packages/core/dev_docs/drafts/scratch.md"
record "$fx/packages/core/dev_docs/decisions" 2026-09-13-a-choice.md 2026-09-13 '## Revisit when'
check "ignored content in a package passes in a repository" 0 "$(verdict "$fx")"
printf 'packages/core/dev_docs/tasks/\n' >> "$fx/.gitignore"
mkdir -p "$fx/packages/core/dev_docs/tasks"
: > "$fx/packages/core/dev_docs/tasks/.task-config.yml"
check "an ignored tasks/ in a package still fails in a repository" 1 "$(verdict "$fx")"

# Every file git lists is filtered before the checks read it, and the package has
# to be found anyway: a dot-entry under tasks/ is dropped as tooling.
fx="$(fixture package-git-tasks-only)"
rm -r "$fx/dev_docs"
git -C "$fx" init -q
mkdir -p "$fx/packages/core/dev_docs/tasks"
: > "$fx/packages/core/dev_docs/tasks/.task-config.yml"
check "a package holding only tasks/.task-config.yml fails in a repository" 1 "$(verdict "$fx")"

# --- 9. a record has one title, and a decision or design a known status ---
# The index lists each record by its `# ` heading, so a record needs exactly
# one. A README's template shows a heading inside a fence, which is not one.
fx="$(fixture title-none)"
raw "$fx/dev_docs/research/2026-09-13-a-survey.md" '---\ncreated: 2026-09-13\n---\n\nNo heading.\n'
check "a record with no title fails" 1 "$(verdict "$fx")"

fx="$(fixture title-two)"
record "$fx/dev_docs/research" 2026-09-13-a-survey.md 2026-09-13 '# A second title'
check "a record with two titles fails" 1 "$(verdict "$fx")"

# raw, not record: record passes its body through %s, which leaves \n as two
# characters, and this case needs the fence on lines of its own.
fx="$(fixture title-fenced)"
raw "$fx/dev_docs/research/2026-09-13-a-survey.md" '---\ncreated: 2026-09-13\n---\n\n# Title\n\n```markdown\n# Not a title\n```\n'
check "a heading inside a fence is not a second title" 0 "$(verdict "$fx")"
raw "$fx/dev_docs/research/2026-09-13-a-survey.md" '---\ncreated: 2026-09-13\n---\n\n# Title\n\nmarkdown\n# Not a title\n'
check "the same heading outside the fence is a second title" 1 "$(verdict "$fx")"

fx="$(fixture status-bad)"
raw "$fx/dev_docs/decisions/2026-09-13-a-choice.md" '---\ncreated: 2026-09-13\nstatus: proposed\n---\n\n# A choice\n\n## Revisit when\n'
check "a decision with status: proposed fails" 1 "$(verdict "$fx")"

fx="$(fixture status-missing)"
raw "$fx/dev_docs/designs/2026-09-13-a-change.md" '---\ncreated: 2026-09-13\n---\n\n# A change\n'
check "a design with no status fails" 1 "$(verdict "$fx")"

fx="$(fixture status-comment)"
raw "$fx/dev_docs/decisions/2026-09-13-a-choice.md" '---\ncreated: 2026-09-13\nstatus: accepted # accepted | superseded\n---\n\n# A choice\n\n## Revisit when\n'
check "a trailing YAML comment is not part of the status" 0 "$(verdict "$fx")"

# --- 10. path fields and supersession ---
# decide FILE FRONT: a decision titled by its stem, with FRONT as extra
# front-matter lines.
decide() {
  local stem
  stem="$(basename "$1" .md)"
  [ "$stem" = README ] && stem="$(basename "$(dirname "$1")")"
  raw "$1" "---\ncreated: ${stem:0:10}\n$2---\n\n# $stem\n\n## Revisit when\n"
}
fx="$(fixture path-dangling)"
decide "$fx/dev_docs/decisions/2026-09-13-a-choice.md" 'status: accepted\nconvention: ../gone.md\n'
check "a convention: that does not exist fails" 1 "$(verdict "$fx")"

fx="$(fixture feeds-dangling)"
raw "$fx/dev_docs/research/2026-09-13-a-survey.md" '---\ncreated: 2026-09-13\nfeeds: ../designs/2026-09-13-gone.md\n---\n\n# A survey\n'
check "a research feeds: that does not exist fails" 1 "$(verdict "$fx")"

fx="$(fixture supersede-ok)"
decide "$fx/dev_docs/decisions/2026-09-13-old.md" 'status: superseded\nsuperseded_by: 2026-09-14-new.md\n'
decide "$fx/dev_docs/decisions/2026-09-14-new.md" 'status: accepted\nsupersedes: 2026-09-13-old.md\n'
check "a reciprocal supersedes/superseded_by pair passes" 0 "$(verdict "$fx")"

fx="$(fixture supersede-bundle)"
decide "$fx/dev_docs/decisions/2026-09-13-old/README.md" 'status: superseded\nsuperseded_by: ../2026-09-14-new.md\n'
decide "$fx/dev_docs/decisions/2026-09-14-new.md" 'status: accepted\nsupersedes: 2026-09-13-old/\n'
check "a bundle on one side of the pair is the same record either way" 0 "$(verdict "$fx")"

fx="$(fixture supersede-oneway)"
decide "$fx/dev_docs/decisions/2026-09-13-old.md" 'status: superseded\nsuperseded_by: 2026-09-14-new.md\n'
decide "$fx/dev_docs/decisions/2026-09-14-new.md" 'status: accepted\n'
check "superseded_by with no supersedes back fails" 1 "$(verdict "$fx")"

fx="$(fixture supersede-no-target)"
decide "$fx/dev_docs/decisions/2026-09-13-old.md" 'status: superseded\n'
check "status: superseded with no superseded_by fails" 1 "$(verdict "$fx")"

fx="$(fixture supersede-still-accepted)"
decide "$fx/dev_docs/decisions/2026-09-13-old.md" 'status: accepted\nsuperseded_by: 2026-09-14-new.md\n'
decide "$fx/dev_docs/decisions/2026-09-14-new.md" 'status: accepted\nsupersedes: 2026-09-13-old.md\n'
check "superseded_by on a record still accepted fails" 1 "$(verdict "$fx")"

# --- 11. relative links resolve ---
fx="$(fixture links-ok)"
record "$fx/dev_docs/research" 2026-09-13-a.md 2026-09-13
raw "$fx/dev_docs/research/2026-09-13-b.md" \
  '---\ncreated: 2026-09-13\n---\n\n# B\n\n[a](2026-09-13-a.md#findings) [web](https://example.com) [top](#a) `[code](gone.md)` [root](/dev_docs/elsewhere.md)\n\n[ref]: 2026-09-13-a.md\n[angle]: <2026-09-13-a.md>\n[^1]: a footnote, not a target\n'
check "a resolving link, URL, anchor, code span, root-relative link, reference and footnote pass" 0 "$(verdict "$fx")"

fx="$(fixture links-ref-angle-broken)"
raw "$fx/dev_docs/research/2026-09-13-b.md" '---\ncreated: 2026-09-13\n---\n\n# B\n\n[x]: <../gone dir/a.md>\n'
verdict "$fx" > /dev/null
check "a missing angle-bracket reference target is named whole" ok \
  "$(grep -qF 'link to ../gone dir/a.md, which does not exist' "$fx.out" && echo ok || echo missing)"

fx="$(fixture links-broken)"
record "$fx/dev_docs/research" 2026-09-13-b.md 2026-09-13 'See [the design](../designs/2026-09-01-gone.md).'
check "a link to a file that does not exist fails" 1 "$(verdict "$fx")"
check "the failure names the line and the target" ok \
  "$(grep -q 'line 7: link to ../designs/2026-09-01-gone.md' "$fx.out" && echo ok || echo missing)"

fx="$(fixture links-ref-broken)"
record "$fx/dev_docs/research" 2026-09-13-b.md 2026-09-13 '[ref]: ../gone.md'
check "a reference definition to a missing file fails" 1 "$(verdict "$fx")"

# CommonMark allows three title forms and balanced parentheses in a target. A
# form the pattern misses is a broken link the check never sees; a target it
# cuts short is a false failure.
fx="$(fixture links-forms-ok)"
record "$fx/dev_docs/research" 2026-09-13-a.md 2026-09-13
raw "$fx/dev_docs/foo_(bar).md" '# Notes\n'
raw "$fx/dev_docs/a b.md" '# Notes\n'
record "$fx/dev_docs/research" 2026-09-13-b.md 2026-09-13 \
  "[s](2026-09-13-a.md 'single') [p](2026-09-13-a.md (paren)) [d](2026-09-13-a.md \"double\") [b](../foo_(bar).md) [a](<../a b.md>)"
check "every title form, balanced parentheses and an angle target pass" 0 "$(verdict "$fx")"

for form in "'t'" '(t)' '"t"'; do
  fx="$(fixture "links-title-$RANDOM")"
  record "$fx/dev_docs/research" 2026-09-13-b.md 2026-09-13 "[x](gone.md $form)"
  check "a missing target with a $form title fails" 1 "$(verdict "$fx")"
done

fx="$(fixture links-paren-broken)"
record "$fx/dev_docs/research" 2026-09-13-b.md 2026-09-13 '[x](../gone_(x).md)'
verdict "$fx" > /dev/null
check "a missing target with parentheses is named whole" ok \
  "$(grep -qF 'link to ../gone_(x).md, which does not exist' "$fx.out" && echo ok || echo missing)"

fx="$(fixture links-fenced)"
raw "$fx/dev_docs/research/README.md" '# Research\n\n```markdown\n[x](../designs/<name>.md)\n```\n'
check "a link inside a README template fence is not checked" 0 "$(verdict "$fx")"

# --- 12. the generated index ---
# A directory opts in by having an INDEX.md, which --write-index creates. The
# check fails while the file differs from what the records generate, and a
# second write changes nothing.
fx="$(fixture index)"
idx="$fx/dev_docs/decisions/INDEX.md"
decide "$fx/dev_docs/decisions/2026-09-13-old.md" 'status: superseded\nsuperseded_by: 2026-09-14-new.md\n'
decide "$fx/dev_docs/decisions/2026-09-14-new.md" 'status: accepted\nsupersedes: 2026-09-13-old.md\n'
check "a directory with no INDEX.md has no index and passes" 0 "$(verdict "$fx")"
python3 "$check_py" --write-index "$fx" > "$fx.write.out" 2>&1
check "--write-index exits 0" 0 $?
check "--write-index creates INDEX.md" ok "$([ -f "$idx" ] && echo ok || echo missing)"
check "it names the file it wrote" 1 "$(grep -c '^wrote dev_docs/decisions/INDEX.md$' "$fx.write.out")"
check "after --write-index the check passes" 0 "$(verdict "$fx")"
check "the index is titled for its directory" ok \
  "$(head -1 "$idx" | grep -qx '# Decisions index' && echo ok || echo missing)"
check "the live decision is in the main table" ok \
  "$(grep -q '^| 2026-09-14 | \[2026-09-14-new\](2026-09-14-new.md) |$' "$idx" && echo ok || echo missing)"
check "the superseded one names what replaced it" ok \
  "$(grep -q 'superseded by \[2026-09-14-new\](2026-09-14-new.md)' "$idx" && echo ok || echo missing)"
before="$(cksum < "$idx")"
python3 "$check_py" --write-index "$fx" > "$fx.write.out" 2>&1
check "a second --write-index changes nothing" "$before" "$(cksum < "$idx")"
check "and reports no write" 0 "$(grep -c wrote "$fx.write.out")"
printf '\nA hand edit.\n' >> "$idx"
check "a hand edit to INDEX.md fails" 1 "$(verdict "$fx")"
check "the failure says to regenerate rather than edit" ok \
  "$(grep -q 'run scripts/dev-docs-layout.py --write-index rather than editing it' "$fx.out" && echo ok || echo missing)"
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
decide "$fx/dev_docs/decisions/2026-09-15-newest.md" 'status: accepted\n'
check "a record added after the write makes the index stale" 1 "$(verdict "$fx")"

# A repo whose contributors don't all have the plugin vendors its own
# generator, and the index's header names that one. The header is the only
# line allowed to differ: the check accepts it, a write keeps it, and it
# cannot hide a stale table.
fx="$(fixture index-vendored)"
idx="$fx/dev_docs/decisions/INDEX.md"
decide "$fx/dev_docs/decisions/2026-09-14-a.md" 'status: accepted\n'
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
vendored='<!-- Generated by just docs-index from each record'"'"'s front matter and title. Edit the records, not this file. -->'
python3 - "$idx" "$vendored" << 'EOF'
import sys
path, note = sys.argv[1], sys.argv[2]
lines = open(path, encoding="utf-8").read().split("\n")
lines[2] = note
open(path, "w", encoding="utf-8").write("\n".join(lines))
EOF
check "an index whose header names a vendored generator passes" 0 "$(verdict "$fx")"
python3 "$check_py" --write-index "$fx" > "$fx.write.out" 2>&1
check "--write-index leaves a vendored header alone" 0 "$(grep -c wrote "$fx.write.out")"
decide "$fx/dev_docs/decisions/2026-09-15-b.md" 'status: accepted\n'
check "a vendored header does not hide a stale table" 1 "$(verdict "$fx")"
check "the failure names the vendored command" ok \
  "$(grep -qF 'run just docs-index rather than editing it' "$fx.out" && echo ok || echo missing)"
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
check "a write regenerates the table and keeps the vendored header" ok \
  "$(grep -qxF "$vendored" "$idx" && grep -q '2026-09-15-b' "$idx" && echo ok || echo missing)"
sed -i.bak 's/Edit the records, not this file/Hand edits welcome/' "$idx" && rm "$idx.bak"
check "a header changed anywhere but its command fails" 1 "$(verdict "$fx")"
check "and fails as out of date, not as a stray file" ok \
  "$(grep -q 'INDEX.md: out of date' "$fx.out" && ! grep -q 'INDEX.md.bak' "$fx.out" && echo ok || echo missing)"

# A README that links its INDEX.md, copied into a repo that has not generated
# one, fails the link check until --write-index runs. That is what keeps a
# copied README from pointing at nothing.
fx="$(fixture index-linked)"
record "$fx/dev_docs/research" 2026-09-13-a.md 2026-09-13
raw "$fx/dev_docs/research/README.md" '# Research\n\nListed in [`INDEX.md`](INDEX.md).\n'
check "a README linking an INDEX.md that does not exist fails" 1 "$(verdict "$fx")"
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
check "and passes once --write-index has made it" 0 "$(verdict "$fx")"

fx="$(fixture index-spike)"
record "$fx/dev_docs/research" 2026-09-13-a.md 2026-09-13
raw "$fx/dev_docs/research/my-spike/ledger.md" '# Ledger\n'
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
check "a research spike gets its own section in the index" ok \
  "$(grep -q '^## Research spikes$' "$fx/dev_docs/research/INDEX.md" && echo ok || echo missing)"
check "and is linked as a directory" ok \
  "$(grep -qF -- '- [`my-spike/`](my-spike/)' "$fx/dev_docs/research/INDEX.md" && echo ok || echo missing)"
check "the spike link resolves, so the check passes" 0 "$(verdict "$fx")"

fx="$(fixture index-deprecated)"
decide "$fx/dev_docs/decisions/2026-09-13-dropped.md" 'status: deprecated\n'
decide "$fx/dev_docs/decisions/2026-09-14-live.md" 'status: accepted\n'
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
idx="$fx/dev_docs/decisions/INDEX.md"
check "a deprecated decision is listed as deprecated" ok \
  "$(grep -q '^| 2026-09-13 | \[2026-09-13-dropped\](2026-09-13-dropped.md) | deprecated *|$' "$idx" && echo ok || echo missing)"
check "below the superseded-and-deprecated heading, not in the main table" ok \
  "$(awk '/^## Superseded and deprecated$/{s=1} /2026-09-13-dropped/{print (s ? "ok" : "main")}' "$idx")"

# A `#` ending a title is part of it unless a space comes before it, as in
# CommonMark, and a bracket in a title is escaped so it cannot end the link.
fx="$(fixture index-title-markup)"
raw "$fx/dev_docs/research/2026-09-13-a.md" '---\ncreated: 2026-09-13\n---\n\n# Prefer C#\n'
raw "$fx/dev_docs/research/2026-09-14-b.md" '---\ncreated: 2026-09-14\n---\n\n# Why a ] breaks ##\n'
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
idx="$fx/dev_docs/research/INDEX.md"
check "a title ending in C# keeps its #" ok \
  "$(grep -qF '[Prefer C#](2026-09-13-a.md)' "$idx" && echo ok || echo missing)"
check "a closing # sequence after a space is dropped, and ] is escaped" ok \
  "$(grep -qF '[Why a \] breaks](2026-09-14-b.md)' "$idx" && echo ok || echo missing)"
check "the escaped index passes the check" 0 "$(verdict "$fx")"

# dprint pads a table cell to its display width, so a wide title padded by
# character count is one the formatter rewrites and the check then calls
# stale. Cross-checked against dprint itself when it is installed.
fx="$(fixture index-wide)"
raw "$fx/dev_docs/research/2026-09-13-a.md" '---\ncreated: 2026-09-13\n---\n\n# 日本語のタイトル ✅ done\n'
record "$fx/dev_docs/research" 2026-09-14-b.md 2026-09-14
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
idx="$fx/dev_docs/research/INDEX.md"
wide="$(grep -F '日本語' "$idx")"
narrow="$(grep -F '2026-09-14-b' "$idx")"
check "a wide title pads to the same display width as a narrow one" \
  "$(printf '%s' "$narrow" | wc -m | tr -d ' ')" \
  "$(printf '%s' "$wide" | python3 -c 'import sys, unicodedata as u; s = sys.stdin.read(); print(sum(2 if u.east_asian_width(c) in "WF" else 1 for c in s))')"
if command -v dprint > /dev/null 2>&1 && (cd "$self" && dprint fmt --stdin INDEX.md < "$idx" > "$fx.dprint" 2> /dev/null); then
  check "dprint leaves the wide-title index unchanged" ok \
    "$(cmp -s "$idx" "$fx.dprint" && echo ok || echo changed)"
else
  printf 'skip dprint cross-check of the wide-title index (dprint unavailable)\n'
fi

# The zero-width classes, as literal UTF-8, each one dprint counts differently
# from a code-point count: a Thai vowel mark, an enclosing mark, a Hangul
# medial jamo, a word joiner and a byte-order mark; with a soft hyphen, a VS16
# emoji and a ZWJ emoji sequence, which it counts as a code-point count would.
# Only dprint can judge these, so the case needs it.
fx="$(fixture index-zero-width)"
raw "$fx/dev_docs/research/2026-09-13-a.md" '---\ncreated: 2026-09-13\n---\n\n# กั a⃝ 가ᅡ a⁠b a﻿b a­b ❤️ 👩‍💻\n'
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
idx="$fx/dev_docs/research/INDEX.md"
if command -v dprint > /dev/null 2>&1 && (cd "$self" && dprint fmt --stdin INDEX.md < "$idx" > "$fx.dprint" 2> /dev/null); then
  check "dprint leaves an index of zero-width characters unchanged" ok \
    "$(cmp -s "$idx" "$fx.dprint" && echo ok || echo changed)"
else
  printf 'skip dprint cross-check of the zero-width index (dprint unavailable)\n'
fi

# A quoted value followed by a YAML comment loses both the comment and the
# quotes, as the parser's contract says; a `#` inside the quotes is kept.
fx="$(fixture index-quoted-comment)"
raw "$fx/dev_docs/research/2026-09-13-a.md" '---\ncreated: 2026-09-13\nquestion: "why # here?" # a note\n---\n\n# A\n'
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
check "a quoted question with a trailing comment is listed bare" ok \
  "$(grep -qF '| why # here? |' "$fx/dev_docs/research/INDEX.md" && echo ok || echo missing)"
raw "$fx/dev_docs/research/2026-09-13-a.md" "---\ncreated: 2026-09-13\nquestion: 'it''s here'\n---\n\n# A\n"
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
check "a single-quoted question with a doubled quote loses its outer quotes" ok \
  "$(grep -qF "| it''s here |" "$fx/dev_docs/research/INDEX.md" && echo ok || echo missing)"

# Write mode checks nothing, but it says which record it left out and why.
fx="$(fixture index-skip)"
raw "$fx/dev_docs/research/2026-02-30-a.md" '---\ncreated: 2026-02-30\n---\n\n# A\n'
python3 "$check_py" --write-index "$fx" > /dev/null 2> "$fx.err"
check "--write-index names a record it could not index, with the reason" ok \
  "$(grep -qF 'skipped dev_docs/research/2026-02-30-a.md: not indexed, 2026-02-30 is not a calendar date' "$fx.err" && echo ok || echo missing)"

fx="$(fixture index-empty-designs)"
raw "$fx/dev_docs/designs/README.md" '# Designs\n'
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
check "an empty designs/ says none are open" ok \
  "$(grep -q 'No designs are open.' "$fx/dev_docs/designs/INDEX.md" && echo ok || echo missing)"

fx="$(fixture index-not-tooling)"
mkdir -p "$fx/dev_docs/tasks" "$fx/dev_docs/.handoffs"
: > "$fx/dev_docs/tasks/a-card.md"
: > "$fx/dev_docs/.handoffs/a-note.md"
python3 "$check_py" --write-index "$fx" > /dev/null 2>&1
check "--write-index writes no INDEX.md into tasks/ or a dot-directory" ok \
  "$([ ! -e "$fx/dev_docs/tasks/INDEX.md" ] && [ ! -e "$fx/dev_docs/.handoffs/INDEX.md" ] && echo ok || echo wrote)"

fx="$(fixture index-misnamed)"
raw "$fx/dev_docs/research/index.md" '# lowercase\n'
check "only INDEX.md is exempt from the record pattern, not index.md" 1 "$(verdict "$fx")"

python3 "$check_py" --bogus "$fx" > /dev/null 2>&1
check "an unknown flag exits 2" 2 $?

# --- 13. this repository's own dev_docs/ passes ---
# The enforcing case. Everything above proves the checker is right; this one
# makes it bind.
python3 "$check_py" "$self" > "$work/corpus.out" 2>&1
corpus=$?
check "this repo's dev_docs/ follows the layout" 0 "$corpus"
[ "$corpus" = 0 ] || sed 's/^/     /' "$work/corpus.out"

if [ "$fail" = 0 ]; then
  printf 'dev-docs-layout.test.sh: all passed\n'
else
  printf 'dev-docs-layout.test.sh: FAILURES above\n'
fi
exit "$fail"
