# Settings

Settings are per user. Each one has a default and applies until you change it. They are not committed to the repository, so teammates may set them differently.

## How to set them

*   In a session: `/plugin configure idea@ideator`.
*   From a terminal: `claude plugin configure idea@ideator`, or `claude plugin configure idea@ideator --values-stdin`.
*   When installing: `claude plugin install idea@ideator --config KEY=VALUE`.

Claude Code enforces the allowed values when you save a setting. Claude learns the settings from the session-start hook, so start a new session after changing one.

## The settings

| Setting | Default | Values | Effect | Since |
|---|---|---|---|---|
| `ideas_dir` | `.ideas` | a folder, relative to the repository root | Where ideas are kept | 0.1 |
| `creation` | `suggest` | `off`, `suggest`, `auto` | How readily Claude opens an idea | 0.1 |
| `summaries` | `true` | `true`, `false` | Whether Claude says what moved after each change | 0.1 |
| `budget_lines` | `1000` | 100 or more | The size budget given to each new idea | 0.1 |
| `check_model` | `sonnet` | `sonnet`, `opus`, `haiku`, `inherit` | The model consistency checks run on | 0.2 |
| `auto_check` | `true` | `true`, `false` | Whether the quick check runs in the background after ordinary changes | 0.2 |

### `ideas_dir`

The folder for idea files, relative to the repository root. Teams should agree on one folder, because the plugin does not notice a second one: two people with different settings would get two indexes and two number sequences.

### `creation`

*   `off`: Claude opens an idea only when you ask.
*   `suggest`: when a problem looks worth tracking, Claude proposes an idea in one line and waits for your yes.
*   `auto`: Claude opens an idea without asking, and says that it did.

Whether a problem deserves an idea is a judgment, so this setting steers Claude rather than triggering anything mechanical.

### `summaries`

When `true`, after a turn that changed an idea, Claude says in one or two lines what moved: new entries, moves, answers. Claude always tells you about reopened questions and warnings, whatever this setting says.

### `budget_lines`

The size budget, in lines, given to each new idea. When a report takes an idea past its budget, Claude offers to prune or fork (see [Working with ideas](working-with-ideas.md#keeping-an-idea-small)). Changing this setting does not change existing ideas; ask Claude to change one idea's budget instead.

A larger file costs more tokens each time Claude reads it: a 1,000-line idea is roughly 12,000–20,000 tokens. Claude reads the selected idea when it is selected and again after a conversation is compacted, not on every message.

### `check_model`

The model the consistency checks run on (both quick and full). `inherit` runs them on your session's model. See [Consistency checks](consistency-checks.md#settings-that-affect-checks).

### `auto_check`

`false` turns off the quick check that runs in the background after ordinary changes and staging commands. Then:

*   session start ends with `· automatic checks off`, and lists ideas with "changes not yet checked";
*   the gates are unchanged, so Claude runs a full check before every merge, every confirmation of a conclusion and every resolve;
*   you can still ask for a check at any time.

Turn it off if the cost of the quick checks matters more to you than catching contradictions as you go.

## What Claude is told

At session start, Claude is told these settings in one line, for example:

```text
Settings: creation=suggest, summaries=true. Checks: check_model=sonnet, auto_check=true.
```
