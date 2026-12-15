#!/bin/sh
# Hook entry point: check for python3 3.9+, then hand the hook to bin/idea.
# Every hook exits 0; without Python only session-start says anything.
name="$1"
here=$(cd "$(dirname "$0")" && pwd)
root="${CLAUDE_PLUGIN_ROOT:-$here/..}"
if ! command -v python3 >/dev/null 2>&1 ||
   ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
  cat >/dev/null 2>&1
  if [ "$name" = "session-start" ]; then
    printf '%s\n' '{"systemMessage": "idea plugin inactive: python3 3.9 or later not found"}'
  fi
  exit 0
fi
python3 "$root/bin/idea" hook "$name" 2>/dev/null
exit 0
