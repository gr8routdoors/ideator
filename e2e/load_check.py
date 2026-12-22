"""The free load check: does Claude Code load the idea plugin, its skill, its agents and its hook?

Runs one `claude -p` in a scratch git repository with a fresh `CLAUDE_CONFIG_DIR` and the plugin
from `plugins/idea` (`--plugin-dir`), without credentials. Claude Code reports the plugin, the
skill and the agents in its `init` event and runs the SessionStart hook before its first model
call, so the check needs no sign-in and costs nothing: the session then ends with "Not logged in",
which is accepted, as is a normal answer.

Usage: python3 e2e/load_check.py [--keep DIR]
Exit codes: 0 every check passed; 1 a check failed (each is printed); 2 `claude` is not installed.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import harness
from harness import Check

DESCRIPTION = "The free load check: does Claude Code load the idea plugin, its skill, its agents and its hook?"
PROMPT = "Say OK."


def result_check(events: list[harness.Event], exit_code: int | None) -> Check:
    """The session ends with a result: an answer, or a refusal for want of credentials."""
    results = harness.result_events(events)
    if not results:
        return Check("the session ends with a result", passed=False, detail=f"no result event (exit {exit_code})")
    last = results[-1]
    if harness.not_signed_in(last):
        return Check(
            "the session ends with a result", passed=True, detail=f"not signed in: {str(last.get('result'))[:80]}"
        )
    return Check("the session ends with a result", not last.get("is_error"), str(last.get("result"))[:120])


def run(base: Path) -> list[Check]:
    scratch = harness.make_scratch(base / "scratch")
    options = harness.SessionOptions(credentials=False, timeout=300)
    session = harness.run_once(scratch.repo, scratch.config, PROMPT, options, base / "events.jsonl")
    checks = harness.load_checks(session.events, harness.manifest_version())
    return [*checks, result_check(session.events, session.exit_code)]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("--keep", type=Path, help="write the scratch repository and the event log here, and keep them")
    args = parser.parse_args(argv)
    if harness.claude_executable() is None:
        print("claude is not installed: npm install -g @anthropic-ai/claude-code", file=sys.stderr)
        return 2
    if args.keep:
        checks = run(Path(args.keep).resolve())
    else:
        with tempfile.TemporaryDirectory(prefix="idea-load-check-") as temp:
            checks = run(Path(temp))
    for check in checks:
        print(check.line())
    bad = harness.failed(checks)
    print(f"\n{len(checks) - len(bad)} of {len(checks)} checks passed.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
