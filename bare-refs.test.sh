#!/usr/bin/env bash
# Tests hooks/bare-refs.sh, the Stop hook that reports a PR, issue or ticket
# reference left without a link in a reply.
# Run: bash bare-refs.test.sh

set -uo pipefail

# shellcheck source=scripts/test_prelude.sh
. "$(dirname "${BASH_SOURCE[0]}")/scripts/test_prelude.sh"

self="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export HOOK="$self/hooks/bare-refs.sh"
export ROOT="$self"

exec python3 "$self/bare-refs.test.py"
