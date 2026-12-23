#!/usr/bin/env bash
# UserPromptSubmit hook. Tells the agent the list labels the user saw.
#
# hooks/link-refs.sh relabels a repeated or nested list number on screen, `B1`
# or `3a`, and the transcript keeps the number the agent wrote. An answer of "B1"
# would then name a label the agent never saw. This reads the labels that hook
# saved for the last reply and adds them to the user's message as context. It
# says nothing when the reply had none, which is nearly always.
#
# Exit 0 on every path: exit 2 here would discard the user's message.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
payload="$(cat)"

PAYLOAD="$payload" python3 "$here/label-context.py" 2>/dev/null

exit 0
