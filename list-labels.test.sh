#!/usr/bin/env bash
# Tests hooks/list_labels.py, which relabels a list number that names two items
# in one reply, and the two hooks that show the labels and tell the agent.
# Run: bash list-labels.test.sh

set -uo pipefail

# shellcheck source=scripts/test_prelude.sh
. "$(dirname "${BASH_SOURCE[0]}")/scripts/test_prelude.sh"

self="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ROOT="$self"

exec python3 "$self/list-labels.test.py"
