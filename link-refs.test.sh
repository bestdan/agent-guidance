#!/usr/bin/env bash
# Tests hooks/link-refs.sh, the MessageDisplay hook that links each PR, issue or ticket
# reference in a reply as it is shown.
# Run: bash link-refs.test.sh

set -uo pipefail

# shellcheck source=scripts/test_prelude.sh
. "$(dirname "${BASH_SOURCE[0]}")/scripts/test_prelude.sh"

self="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export HOOK="$self/hooks/link-refs.sh"
export ROOT="$self"

exec python3 "$self/link-refs.test.py"
