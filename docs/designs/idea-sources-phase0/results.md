# Release 5, Phase 0: prototype results

Run on 2026-12-26, from 17:15 UTC. This is the record of steps 1 and 2 of "Phase 0: Prototypes" in [`../idea-sources.md`](../idea-sources.md). "What to change in the spec" lists what follows; those changes were made to the spec the same day.

**Two tests of step 1.** The first missed the bar for judging. The rules were rewritten, and a second test on 150 new entries met it ("Step 1 again").

**Not done yet:** the second reading of the five pages (step 2) and step 3 (the view). What was step 4 until 2027-01-01, a test of Team Mind's search, moved to the plugin that will draft imports from it ([`../team-mind-import.md`](../team-mind-import.md)). Nothing here reads, stores or compares a source's address: sources have plain labels.

## The bars

| Step | Bar | Number | Met? | What it decides |
|---|---|---|---|---|
| 1, writing | 95% of citations accepted the first time | 108 of 108: 30 reports on the three documents, 78 more by a helper on 13 others | Yes | The rule for naming a passage stays |
| 1, what a change means | Fewer than one in ten changed passages matter: session start says nothing | 10 of 57 changed passages (18%); 7 of 57 (12%) without the three close calls | Not fewer | Session start names every changed passage, as proposed |
| 1, judging from the reason | 90% agree with a judgment from both texts | 50 of 57 (88%) | **No** | The rule is rewritten and measured again |
| 1, judging from the reason | None called good that is not | 4 called good that were not | **No** | As above |
| 1, measured again | The same two | 46 of 57 (81%), and none called good that is not | Half | The new instruction for judging is worth keeping. It needs a new set of entries before the bar counts as met |
| 1 again, writing | 95% accepted the first time | 150 of 150, by three helpers on 18 documents, each cited by its lines | Yes | The rule for the narrowest passage stays |
| 1 again, judging from the reason | 90% agree, and none called good that is not | Two judges: 52 and 53 of 55 (95% and 96%), and **none called good that is not** | **Yes** | The rules for the passage, the reason and the judging stay as rewritten |
| 2, first reading | No line of a cited passage reworded | 5 of 5 pages came back as a summary, not as their text | **No**, whatever the second reading shows | The skill saves a page with a download command, not with the web fetch tool |

**Who did what.** One agent wrote the prototype, the thirty reports and the judgment from both texts. It had read the spec. The 78 reports and the blind judgments are a helper's: the small model behind the web fetch tool, which got one document and the request in [`prompts.md`](prompts.md) and nothing else. No other helper was available. No person has checked any of it.

**How far to trust the numbers of the first test.** They are small: 57 changed passages from 13 documents, 52 of them different. The documents are public technical documentation, with 1 to 3 years between the two versions, so a change is larger than what a person would see week by week. The second judging instruction was written after its author had seen where the first one failed, and was tried on the same entries.

## What to change in the spec

1.  **Saving a page ("Reading a source", the skill).** Say that the text of a page comes from a download command, or from a browser's own text, and never from a tool that answers a question about the page. Such a tool gives a summary, worded anew each time, so its hash means nothing and every later reading would be `changed`. When the agent has no way to get the text itself, it says so and asks the person for it.
2.  **The date.** The web fetch tool answered from stored copies up to 12 days old, and in one case two months old (`k8s-skew`, below). A date written from the clock would have been wrong. With change 1 this goes away; the skill should still say to use the tool's own date when it gives one.
3.  **Which passage to cite.** Put the narrow choice first: *when the entry rests on one paragraph, list item or table row, cite its lines; cite a heading only when the entry rests on the section as a whole.* Today's text leads with "a section about one thing is cited by its heading". With the one closest paragraph in place of the section, 28 of the 47 needless notices would not have come up, and none of the 10 real ones would have been missed ("A narrower passage").
4.  **The reason.** Three additions to the rule:
    *   It states the fact and its scope: the value, the list, the condition, and *"the only exception"* or *"in every case"* where the passage says so. The words "the sole exception" are what let the judge see that a second exception had been added; without them the same change was missed.
    *   It does not say where in the passage the fact stands, or that the entry would change if the text did. Many of the helper's reasons did only that, and they help nobody.
    *   While writing it, the agent checks that the passage says **all** the entry says. Asked to do so, the helper found 5 of 19 of its own entries wider than their passage, such as "only active branches" where the text says that active ones can.
5.  **Judging a changed passage ("What became of a passage", the skill).** Give the agent the second wording: compare point by point; a new exception, condition or further case counts as a change; so does a plan that has since been carried out; "it still says something like it" is not enough. When the checkout has the copy, use both texts, as the spec already says.
6.  **`passage gone` is never judged from the reason.** 10 of 67 ended there. In three (E37, E63, E65) what the entry rests on stood under another heading, or none, in the same document; in the other seven it did not, and nothing in the document said why. The agent looks for it in the document and otherwise asks.
7.  **Small gaps in the rules for finding a passage**, met while building the prototype:
    *   whether an HTML ID or a timestamp inside a fenced code block counts (a heading there does not);
    *   whether the marks inside a heading are part of its text. The prototype says yes: `` `cargo yank` `` is cited with its backticks, which the helper did unasked;
    *   an `h1` to `h6` element that runs over several lines.

No change is needed to the hash. Of the 57 changed passages only 2 differed in line breaks alone, and 2 more only in the level of their headings.

## Step 1: passages and reasons

### The prototype

[`passage.py`](passage.py) finds a passage by lines, timestamp and speaker, heading, HTML ID or `whole document`, hashes it, refuses one that is absent or there twice, and gives the state of a citation against a later text. Its self-test includes the spec's own example (`8888630012b156cb`). It does not cover files that are not text. `python3 passage.py` runs the self-test.

### Writing

| Set | Writer | Reports | Passages | Refused |
|---|---|---|---|---|
| [`citations-30.tsv`](citations-30.tsv): release 2's transcript (332 lines), a wiki page (27 lines), release 4's design document | One agent, from the spec's rules, with line numbers in view | 30, ten for each | 9 timestamps, 14 line ranges, 7 headings | 0 |
| [`citations-edited.tsv`](citations-edited.tsv): 13 public documents | The helper | 78, six for each | 78 headings | 0 |

*   No report was changed after its first check. The hashes were computed only when all thirty were written.
*   The first set is weak evidence on its own: its writer knew the rules and had an interest in keeping them. The second is better, but its writer could only use headings and IDs.
*   Names that are there twice are rare in these texts. Two of the 13 documents have any (`prom-storage`: "Overview" three times, "Usage" twice; `k8s-skew`: three component names twice). The helper cited none of them.
*   One name became double later (`kube-proxy`). The rule for that case worked: neither section had the hash, so it was `changed`.

### Comparing with the later text

| Label | Document | Older | Later | Hash of the whole text, older and later |
|---|---|---|---|---|
| `node-releases` | nodejs/node, `doc/contributing/releases.md` | v18.0.0 | v22.0.0 | `019c978278a58c8f` `ca7aa8cfce695a01` |
| `prom-storage` | prometheus/prometheus, `docs/storage.md` | v2.40.0 | v3.0.0 | `9dcc9ee371f5a770` `36164aae6b025fc2` |
| `prom-flags` | the same, `docs/feature_flags.md` | v2.40.0 | v3.0.0 | `ed87d87a67985155` `0caa3b9429158121` |
| `cargo-resolver` | rust-lang/cargo, `src/doc/src/reference/resolver.md` | 0.60.0 | 0.80.0 | `eaea19e162cff353` `90eba483e5eac052` |
| `cargo-publishing` | the same, `src/doc/src/reference/publishing.md` | 0.60.0 | 0.80.0 | `b60c6ec27c10ab18` `9286da82fcad0c92` |
| `k8s-skew` | kubernetes/website, `content/en/releases/version-skew-policy.md` | snapshot-initial-v1.24 | main, 2026-12-26 | `5340fb23abdf90c3` `ab10c2fdfefd106f` |
| `vite-build` | vitejs/vite, `docs/guide/build.md` | v3.0.0 | v6.0.0 | `8b41d4c4dbc7c2d5` `fa43bf205158b951` |
| `vite-env` | the same, `docs/guide/env-and-mode.md` | v3.0.0 | v6.0.0 | `59a817cd842b483b` `3f7c3be02c8c1f9a` |
| `containerd-releases` | containerd/containerd, `RELEASES.md` | v1.6.0 | v2.0.0 | `82cebb6bb4eb987b` `2b5988ad35061940` |
| `otel-sdk` | open-telemetry/opentelemetry-specification, `specification/trace/sdk.md` | v1.10.0 | v1.35.0 | `b49a290ffc73d679` `f69b75a132096c47` |
| `ruff-config` | astral-sh/ruff, `docs/configuration.md` | v0.1.0 | 0.8.0 | `60d02ccc2314b73e` `7d880d64f58d0164` |
| `helm-contributing` | helm/helm, `CONTRIBUTING.md` | v3.5.0 | v3.16.0 | `d9d9001f30312985` `4c08c62648753826` |
| `poetry-config` | python-poetry/poetry, `docs/configuration.md` | 1.2.0 | 1.8.0 | `3a878c1e62df2655` `2e624434bb988961` |

To repeat it, save the two versions of each as `old/<label>.md` and `new/<label>.md` in a folder and run `python3 measure.py FOLDER`. These documents were taken in place of this repository's own because the helper could read them in both versions without seeing anything of this project.

| State | Citations |
|---|---|
| `as read` | 11 |
| `changed` | 57 |
| `passage gone` | 10 |

The helper's judgments of `k8s-skew` came from the tool's stored copy of 2026-10-23, not from the text compared here. Its answers quote the same limits.

### Judging

The judgment from both texts was made first, and written down before any blind judgment was asked for. It is about the entry as worded. It covers the 57 `changed` ones: for `passage gone` there is no passage to show the second judge.

| | Holds, judged so | Holds, called "not" | Holds, "cannot tell" | Does not hold, judged so | Does not hold, "cannot tell" | **Does not hold, called good** | Agree |
|---|---|---|---|---|---|---|---|
| First wording | 44 | 2 | 1 | 6 | 0 | **4** | 50 of 57 |
| Second wording | 38 | 7 | 2 | 8 | 2 | **0** | 46 of 57 |

**The ten that no longer hold.** Three are close calls, marked in the file.

| Entry | What happened | First wording | Second wording |
|---|---|---|---|
| E14 (close) | A second exception, for a nightly-only option | Called good | Not |
| E27 | Two versions became three | Not | Not |
| E29 | Two versions became three, and one rule was dropped | Not | Not |
| E31 | Safari 13 became 14 | Not | Not |
| E33 | The whole claim is gone | Not | Cannot tell |
| E36 (close) | The default now depends on the number of entries | Called good | Not |
| E53 (close) | A planned removal was carried out; the row only got a tick | Called good | Not |
| E66 | The default was turned around | Not | Not |
| E74 | The note the claim rests on is gone | Not | Cannot tell |
| E75 | The setting now looks for an existing environment first | Called good | Not |

All four that were called good have one shape: the passage still has the entry's words, and something was **added** to them. A changed number was never missed.

**The nine false alarms of the second wording** are not all mistakes:

*   In six (E02, E06, E24, E50, E52, E59) the entry already said more, or left out more, than the older text did. The judge found a fault of the import, not of the edit. Change 4 is meant to catch these when the reason is written.
*   In three (E08, E32, E47) the passage did get a new condition or case, which the judgment from both texts took to leave the entry standing. A stricter judge could side with the helper. Then 13 of 57 would no longer hold, and the first wording would have called seven good that are not.

**Better reasons alone did not do it.** For four documents the helper wrote the reasons again, by a stricter rule and from the older text. It called 5 of the 19 entries too wide. The other 14 were judged with the second wording, once with the old reasons and once with the new:

| 14 entries, 6 of which no longer hold | Agree | Called good that is not |
|---|---|---|
| Old reasons | 13 | 0 |
| New reasons | 12 | 1 (E14) |

The new reason for E14 had lost "the sole exception". So most of the gain came from the instruction for judging, and what a reason adds is the scope of the fact.

### A narrower passage

All 78 reports cite whole sections, half of the changed ones longer than 30 lines. As a check, `measure.py` takes for each changed citation the paragraph of its section that shares most words with the entry, and cites that by its lines:

| | `as read` | `moved` | `changed` |
|---|---|---|---|
| The 47 that hold | 3 | 25 | 19 |
| The 10 that do not | 0 | 0 | 10 |

`moved` is not raised unasked, so the person would have had 29 notices in place of 57, and about one in three of them would have mattered in place of one in six. This is a mechanical choice made afterwards, not an agent's, and an exception added in another paragraph would be missed; none was here.

## Step 1 again: new entries, by the rewritten rules

Run on 2026-12-26, from 20:50 UTC, on documents the first test had not used.

**Who did what.** Seven agents, each new and with nothing but its own task and files ([`prompts.md`](prompts.md)): three wrote the entries from the older texts, two judged from both texts, and two judged blind, from the entry, its reason, what stands at the cited place now and the newer document. None saw the spec, the first test or another's answers. A script found the passages and the states. The entries, reasons, states and verdicts are in [`citations-second.tsv`](citations-second.tsv).

| State against the newer text | Citations |
|---|---|
| `as read` | 19 |
| `moved` | 76 |
| `changed` | 55 |
| `passage gone` | 0 |

**The judgment from both texts.** The two judges gave the same verdict for all 55, counting the few close calls by the side they leaned to: 34 still hold and 21 do not. Eight of the 21 were a close call for at least one of them (N32, N54, N94, N105, N117, N118, N122, N125; for N117 and N125 that was the second judge, whose notes are not in the table).

| Blind judge | Holds, judged so | Holds, called "not" | Does not hold, judged so | Does not hold, "cannot tell" | **Does not hold, called good** | Agree |
|---|---|---|---|---|---|---|
| First | 32 | 2 | 20 | 1 | **0** | 52 of 55 |
| Second | 32 | 2 | 21 | 0 | **0** | 53 of 55 |

*   **Both false alarms are the same two**, N91 and N138. In each the document adds something beside the entry, one more thing a headless run leaves alone and one more blocked file pattern, and the reason had said "precisely" or "exactly these patterns". They cost a look, and hide nothing.
*   **Fewer notices, and more of them matter.** 55 of 150 citations would have been raised, and 21 of those (38%) mattered. In the first test it was 57 of 78, and 10 (18%).
*   **Lines that were edited have nearly always shifted too.** In 51 of the 55 the text the entry is about stood on other lines, before or after the cited ones, and in two more it was gone. What stood on the cited lines was often about something else. Both blind judges found the text by its content, or rightly found it gone. So for lines, "what stands there now" is only where the agent starts to look, and the skill has to say so. Working the new place out by comparing the two texts was tried: it met the place the judges found in 42 of the 55, and was often far too wide. It is not worth its code, which is not kept here.

**How far to trust it.** 55 changed passages from 18 documents, four of them this repository's own guide and skill, a few days apart, and fourteen public ones, one to three years apart. Every agent was of the same kind, so they can share a blind spot. No person has checked the verdicts.

| Label | Document | Older | Later | Hash of the whole text, older and later |
|---|---|---|---|---|
| `am-config` | prometheus/alertmanager, `docs/configuration.md` | v0.24.0 | v0.27.0 | `30cef4dc8accc94d` `3dbd553c5aec6040` |
| `black` | psf/black, `docs/the_black_code_style/current_style.md` | 22.1.0 | 24.8.0 | `eafb2c7ec995ccc4` `8f1d9412a363e83b` |
| `cargo-profiles` | rust-lang/cargo, `src/doc/src/reference/profiles.md` | 0.60.0 | 0.80.0 | `ffe2fecdf16f1b1e` `6f9112eb7ca02b7c` |
| `cargo-workspaces` | the same, `src/doc/src/reference/workspaces.md` | 0.60.0 | 0.80.0 | `76fcf6681ce7475d` `e2259dc721567bf7` |
| `etcd-maint` | etcd-io/website, `op-guide/maintenance.md`, main | v3.4 | v3.6 | `9b419828baee6bb5` `6398ce977c33a43d` |
| `idea-importing` | this repository, `docs/guide/importing.md` | `3ae7ba4` | `24b7fd7` | `b6d023a48dbf14ef` `12c7bcf286d94f6c` |
| `idea-reference` | the same, `docs/guide/reference.md` | `3ae7ba4` | `24b7fd7` | `4309792c69e8d6a4` `a3f907c92197e02d` |
| `idea-skill` | the same, `plugins/idea/skills/idea/SKILL.md` | `3ae7ba4` | `24b7fd7` | `6e60ce100392611f` `cde319b42b51d51f` |
| `idea-upgrading` | the same, `docs/guide/upgrading.md` | `3ae7ba4` | `24b7fd7` | `40f3c4864ebe9c3b` `ab43b12d4dd4205d` |
| `k8s-job` | kubernetes/website, `concepts/workloads/controllers/job.md` | snapshot-initial-v1.24 | snapshot-initial-v1.31 | `e3ca589ca8e22d52` `063390e1d9d69ff6` |
| `loki-retention` | grafana/loki, `docs/sources/operations/storage/retention.md` | v2.7.0 | v3.2.0 | `04932b147a938fc2` `ca680991cf5eb3fe` |
| `node-collab` | nodejs/node, `doc/contributing/collaborator-guide.md` | v18.0.0 | v22.0.0 | `fbe517fbc1e9da82` `d0bbee80b31d7315` |
| `otel-env` | open-telemetry/opentelemetry-specification, `sdk-environment-variables.md` | v1.10.0 | v1.35.0 | `47ce2cb594c211ad` `14e0c833d141beb6` |
| `pip-cache` | pypa/pip, `docs/html/topics/caching.md` | 22.0 | 24.2 | `f381d3931dfceffa` `6e73541a5844784d` |
| `poetry-lib` | python-poetry/poetry, `docs/dependency-specification.md` | 1.2.0 | 1.8.0 | `0996e917abe6b6c7` `d2c84f9b7a26e779` |
| `pytest-comp` | pytest-dev/pytest, `doc/en/backwards-compatibility.rst` | 7.0.0 | 8.3.0 | `fbbf1b42c27f27f6` `b0a046355ece4e41` |
| `ruff-form` | astral-sh/ruff, `docs/linter.md` | v0.2.0 | 0.9.0 | `5328c0a39d087c89` `6706c9a8a71fc3df` |
| `vite-server` | vitejs/vite, `docs/config/server-options.md` | v3.0.0 | v6.0.0 | `b4880d7c0ff68511` `0fbf8814eb55dffd` |

## Step 2: reading pages, first reading

[`pages-reading-1.md`](pages-reading-1.md) has what the web fetch tool gave for five pages of different kinds, with the UTC times. It was asked for the whole text, word for word. It refused five times and gave a summary of its own. Asked for one section of a plain Markdown file, it refused too, and named a limit of 125 characters for a quotation.

*   No passage of these pages can be cited from that text, so there was nothing to hash, and the bar is not met by this tool.
*   The tool answered from stored copies between 8 hours and 12 days old.
*   The pages were not compared line by line with the originals: a download of each was tried once, and this environment's network settings refuse all five hosts. The 13 documents of step 1 were downloaded without trouble, so a download does give the text itself where the host is allowed.

**Still to do:** the second reading, at least an hour later, best with a download command in an environment that allows these hosts, since a second summary would only show that summaries differ.
