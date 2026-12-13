# Idea: a Claude Code plugin for tracking a thought and the reasoning through it

*   **Author:** Devon
*   **Status:** Draft
*   **Date:** 2026-12-13

--------------------------------------------------------------------------------

## Overview

`idea` is a Claude Code plugin that keeps the reasoning behind a decision in a file, so a team can pick a problem back up without rediscussing it. An **idea** is one Markdown file per problem. It holds the problem statement, the constraints, the assumptions, the open questions, the insights, the conclusions, and the options that were tried and dropped. Every entry records where it came from: a person said it, it was found in the repository, it was reasoned from other entries, or it was assumed.

The test the file must pass: delete the conversation that produced it, and a person or agent reading only the idea file can carry on at full quality.

The plugin does three kinds of work. A script shipped with the plugin performs every write to an idea file, so numbering, the header, the index and file moves are exact and cost the agent no tokens. A skill lets a person and the agent work with ideas: open one, add to it, move an entry when the thinking changes, fork a new idea from an old one, and close it. Hooks run at session start and on each message to flag ideas that have stalled, offer open ideas to work on, and show which idea is active.

The design carries forward the inquiry model from TinkerBuild's SPEC-014 and ADR-011: the file shape, the entry types and the rules for when an entry may claim a type. It does not carry forward TinkerBuild's workflow, orchestrator or story process. The plugin stands alone.

## The Problem

Design reasoning lives in conversations, and conversations disappear. A week later someone asks why a choice was made, and the team either cannot answer or reconstructs the argument from scratch, often reaching a different result or re-proposing an option that was already rejected. Inside a single long session the same loss happens faster: when Claude Code compacts a conversation it keeps recent text and drops the reasoning behind it, so the agent re-derives settled points and loses detail without any sign that it did.

TinkerBuild tried a fix and showed that the practice works. Its "inquiry" files were kept by hand on four problems, and they caught a missing declaration in a workflow definition, a dropped retry policy, two conclusions that did not hold, and an entry-number collision, each of which would otherwise have been re-derived or shipped.

The same experience showed what fails when the files are kept by hand:

*   **Bookkeeping drifts.** The registry of inquiries was meant to be generated from the files but was edited by hand; three of its four rows disagreed with the files they described, two by about a week.
*   **Counters come from memory.** How many times a file was updated, when it last made progress, and how often an entry moved were typed by the same agent whose fading memory the file exists to make up for.
*   **Concurrent writes collide.** Four agents writing one file at once produced eleven entries with clashing numbers.
*   **Nobody else can use it.** There is no command to start one, no shape to fill in, and nothing outside TinkerBuild that would suggest it.

The proposed solution keeps the file and moves every mechanical part of it into code: one script writes, so the header, numbers and index are always right; the agent's judgment is spent only on what is actually judgment, such as what type an entry deserves and whether an idea is finished.

## Goals

*   **Re-entry from the file alone.** A reader given only an idea file, with no conversation, can state the problem, the current conclusions and the next open question. This is checked by a fresh-reader review that sees nothing but the file.
*   **Every write goes through the script.** Claude's file-editing tools are refused on any file in the ideas folder. After every script operation, the header counters match the body and the integrity check passes.
*   **Identifiers are permanent.** An entry number or idea number is never handed out twice. Every citation still resolves after an entry is moved, merged or pruned.
*   **The index never drifts.** `index.yml` is identical to a fresh regeneration from the idea files after every operation, and the integrity check fails when it is not.
*   **The whole life of an idea is supported without hand-editing:** open, record entries, move an entry, fork a new idea, prune an answered question, close, archive, restore, list, and check.
*   **No answer is lost.** An answered question can be pruned only once its answer is recorded in an insight or conclusion that still stands.
*   **Closing settles every entry.** An idea closes only when every live entry is in `Conclusions` or has been dropped with a reason.
*   **Session start is useful and quiet.** Stalled ideas are listed, ranked by the three signals carried from ADR-011; open ideas are offered for selection; the active idea is shown to the user on each message by the script, with no model tokens spent.
*   **Configuration lives in Claude Code plugin settings:** the ideas folder (default `.ideas`), how eagerly ideas are opened, whether the agent reports what moved each turn, and the size budget.
*   **Missing Python is obvious and harmless.** Without a usable `python3`, the user sees one message saying the plugin is inactive, and no hook errors.

## Non-Goals

*   **Importing existing documents into an idea.** Planned for version 2.
*   **Routing conclusions into other documents.** The `Conclusions` section is the output; other tools may read it.
*   **Any TinkerBuild process:** workflows, orchestrator, spec index, stories or acceptance criteria.
*   **Enforcing the rules for entry types in code.** Whether an insight has enough evidence or a conclusion was confirmed stays a judgment, written down as rules and checked by the fresh reader, not refused by the script.
*   **A threshold for "this entry moves too often."** Movement is counted and shown, but no number triggers anything until real use shows what a bad number looks like.
*   **Blocking shell commands that write idea files.** A `sed -i` run through the shell is not stopped beforehand; the integrity check reports it afterwards.
*   **A configuration file committed to the repository.** Settings are per user for now; revisit when ideas may be stored outside a repository.

## Open Questions

*   **Default for opening ideas.** ADR-011 defaults to `auto` (open without asking). For a plugin that people did not design themselves, `suggest` (propose and wait for a yes) is proposed. Which?
*   **Default for per-turn summaries.** Proposed `on`, as in ADR-011.
*   **Default size budget.** Proposed 1000 lines, as in ADR-011, overridable per idea.
*   **Starting EGM's reviewers from this plugin.** Claude Code does not document whether one plugin can start another plugin's reviewer or read its files. To be settled by a prototype before the Technical Plan relies on it.
*   **How the per-message notice looks.** The hook's notice is shown by Claude Code, possibly styled as a warning. To be settled by a prototype.
