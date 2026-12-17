"""Build the notify fixture idea: documents/notify.md imported for review, through the release 2 writer.

Usage: build_notify.py [work dir]

Stages the document with `idea stage --new --source notify.md <path>` in a scratch git repository,
merges it with `idea merge --approved-by … --expect <digest>`, runs `idea check`, and copies the idea
to ideas/notify/IDEA-001.md. Release 2 has no `--for-review` (OQ8, release 3), so the script follows
OQ8 by hand: no staged conclusion, no `confirm`, no move to CN; every decision the document records
as made is staged as an option whose body says so.

Writes beside the idea:
  ideas/notify/build-report.md       entries by key, placeholder, final ID and passage; left out
  ideas/notify/assigned.json         key -> final ID
  ideas/notify/stage-result.json, merge-result.json, check-result.json   the writer's results
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

WRITER = "/home/user/ideator/plugins/idea/bin/idea"
HERE = Path(__file__).resolve().parent.parent          # docs/designs/idea-hostile-review-phase0
SOURCE = HERE / "documents/notify.md"
OUT = HERE / "ideas/notify"
DOC = "notify.md"
TODAY = "2026-12-17"
APPROVER = "Devon"
DECIDED = "The document records this as decided."

TITLE = "Notify: a notification delivery service"
PROBLEM = ("Each product team sends its own email through the legacy mailer and its own push through a copy "
           "of the same FCM client, so nobody can say what was sent to a user, and every team has written "
           "its own retries. notify.md proposes one service that delivers email and push for every team.")

# (key, prefix, headline, passage, body lines, tail lines, extra)
# Tail lines may name other entries as {key}; they are replaced by placeholders, then final IDs.
# extra: priority for R ("must", reason).
E = []


def entry(key, prefix, headline, passage, body=(), tail=(), priority=None):
    E.append(dict(key=key, prefix=prefix, headline=headline, passage=passage, body=list(body),
                  tail=list(tail), priority=priority))


def option(key, headline, passage, quote, tail=()):
    entry(key, "O", headline, passage, [f"{DECIDED} \"{quote}\""], ["*addresses:* {IDEA}"] + list(tail))


# ---- Requirements -----------------------------------------------------------------------------
REQ = ("must", "Requirements: \"The service must meet these\"")
entry("r-api", "R", "A caller sends a notification with one API call: user ID, template ID, variables and an optional idempotency key.",
      "Requirements", ["Requirement 1."], priority=REQ)
entry("r-sec60", "R", "Security alerts reach the user within 60 seconds, at any time of day.",
      "Requirements", ["Requirement 2: password reset, new sign-in, changed email address."], priority=REQ)
entry("r-switch", "R", "A user can turn each channel on or off for everything but security alerts, effective from the next message.",
      "Requirements", ["Requirement 3."], priority=REQ)
entry("r-push-hour", "R", "No user receives more than 10 push notifications an hour from Notify, apart from security alerts.",
      "Requirements", ["Requirement 4: \"however many teams are sending\"."], priority=REQ)
entry("r-support", "R", "Support can see what was sent to any user in the last 90 days, by which channel, and whether the provider accepted it.",
      "Requirements", ["Requirement 5."], priority=REQ)
entry("r-avail", "R", "The send API is available 99.9% of each month.",
      "Requirements", ["Requirement 6."], priority=REQ)
entry("r-load", "R", "The service absorbs three times the average load without falling behind.",
      "Requirements", ["Requirement 7."], priority=REQ)
entry("r-transactional", "R", "Notify is the one API for transactional notifications: those triggered by the user's action or by something that happened to their account.",
      "Goals", ["Listed as a goal."], priority=("should", "Goals: listed as a goal"))
entry("r-channels", "R", "Version 1 delivers by email and by push, on iOS and Android.",
      "Goals", ["Listed as a goal."], priority=("should", "Goals: listed as a goal"))
entry("r-no-sms", "R", "SMS and an in-app inbox are out of scope for version 1.",
      "Non-goals", ["\"Both are planned for a later version.\""], priority=("won't", "Non-goals"))
entry("r-no-campaign", "R", "Notify is not a campaign tool: segmenting, scheduling and A/B testing stay with Growth's marketing platform.",
      "Non-goals", priority=("won't", "Non-goals"))
entry("r-no-copy", "R", "Notify does not change how templates are written: product teams keep owning their copy.",
      "Non-goals", priority=("won't", "Non-goals"))

# ---- Questions --------------------------------------------------------------------------------
entry("q-sms", "Q", "Should security alerts also go by SMS once Notify supports SMS?", "Open questions")
entry("q-review", "Q", "Who reviews changes to notify-templates: the Platform team, or each product team for its own templates?",
      "Open questions")

# ---- Options (decisions the document records as made) -----------------------------------------
option("o-parts", "Notify has four parts: the API, the dispatcher, channel workers and provider adapters.", "Architecture",
       "The dispatcher takes each message from the queue, loads the user's preferences and quiet hours, "
       "chooses the channels, checks rate limits, and hands one delivery per channel to a channel worker.")
option("o-store", "The queues are SQS standard queues; the message store is Postgres with one primary and one read replica.",
       "Architecture", "The queues are SQS standard queues.")
option("o-sendapi", "The send API is POST /v1/notifications, answering 202 with a message ID; a repeated idempotency key within 24 hours sends nothing.",
       "The send API", "returns the first request's message ID and sends nothing")
option("o-ses", "Email goes through Amazon SES rather than SendGrid.", "Email",
       "We chose SES over SendGrid because SES's deliverability for our sending domain is better than SendGrid's.",
       ["*rests on:* {i-ses}"])
option("o-plaintext", "Every email has a plain-text part as well as the HTML part.", "Email",
       "Every email has a plain-text part as well as the HTML part.")
option("o-push", "Push goes directly to FCM and APNs and carries the full message text and a thumbnail inline.", "Push",
       "a push carries the full message text and a thumbnail inline", ["*rests on:* {i-apns}"])
option("o-templates", "Templates live in notify-templates, each declaring its variables, and the API refuses a send whose variables do not match.",
       "Templates", "the API refuses a send whose variables do not match")
option("o-render", "Templates are rendered in the channel worker at send time, not when the API accepts the message.", "Templates",
       "Templates are rendered in the channel worker at send time", ["*rests on:* {i-render}"])
option("o-tplrelease", "A template change is reviewed, merged and released like code.", "Templates",
       "A template change is reviewed, merged and released like code.")
option("o-switch", "Each user has one switch per channel, both on by default, and no per-category preferences in version 1.",
       "Preferences", "We do not offer per-category preferences in v1", ["*rests on:* {i-92}"])
option("o-sec-switch", "Security alerts ignore the channel switches: always by email, and by push too when push is on.", "Preferences",
       "Security alerts ignore the channel switches.")
option("o-quiet", "Quiet hours, by default 22:00 to 07:00 in the user's time zone, apply to every notification, security alerts included.",
       "Quiet hours", "Notify sends nothing to a user during their quiet hours.")
option("o-quiet-utc", "The dispatcher converts quiet hours to UTC with the profile's time zone; a user without one is treated as in UTC.",
       "Quiet hours", "A user with no time zone in their profile is treated as being in UTC.")
option("o-ratelimit", "The dispatcher limits push to 10 per user per day in a Redis sliding window; over the limit is dropped, not retried; security alerts are exempt.",
       "Rate limits", "refuses a delivery over the limit of 10 push notifications per user per day")
option("o-campaigns", "Notify also sends Growth's marketing campaigns through the same SES account, throttled to 500 messages per second.",
       "Rate limits", "Notify also sends Growth's marketing campaigns, of up to 2 million messages each, through the same account.",
       ["*rests on:* {i-seslimit}"])
option("o-retry", "Every failed provider call is retried: the channel worker hands the delivery back to the router, which re-queues it with a delay.",
       "Retries", "Every failed provider call is retried.")
option("o-attempts", "A delivery is attempted at most four times: first, then after 30 seconds, 2 minutes and 10 minutes, with 20% jitter either way.",
       "Retries", "A delivery is attempted at most four times: the first attempt and three retries")
option("o-sec-retry", "Security alerts use a separate high-priority queue and are retried after 5, 10 and 20 seconds.", "Retries",
       "so that a retried alert still arrives within its 60 seconds")
option("o-attemptlog", "Each attempt is logged with the message ID, channel, attempt number and provider response.", "Retries",
       "Each attempt is logged")
option("o-dlq", "A delivery moves to the dead-letter queue after its sixth failed attempt, and is replayed with notify-replay.",
       "Dead letters", "moved to the dead-letter queue after its sixth failed attempt",
       )
option("o-nobody", "Message bodies are never stored: a message row holds the template ID and a hash of the variables.",
       "Data model", "Message bodies are never stored")
option("o-tables", "Postgres also holds deliveries, preferences (with quiet hours in local time) and device tokens.",
       "Data model", "`device_tokens`: user ID, platform, token, updated at.")
option("o-retention", "Rows older than 90 days are deleted every night.", "Data model",
       "Rows older than 90 days are deleted every night.")
option("o-support", "Support gets a Notifications tab, and Notify stores the full rendered body of every message for 90 days.",
       "Support view", "Notify stores the full rendered body of every message for 90 days")
option("o-rollout", "Roll out in four steps, each after a week without incident, ending with the legacy mailer off at the end of Q2 2027.",
       "Rollout", "Turn off the legacy mailer at the end of Q2 2027.")

# ---- Insights ---------------------------------------------------------------------------------
entry("i-today", "I", "Each team sends its own email and push and has written its own retries.", "Summary",
      ["\"Nobody can answer 'what did we send this user yesterday?'\""])
entry("i-volume", "I", "In November the legacy mailer sent 31 million emails and the push clients about 5 million notifications.",
      "Background and load", ["The email figure is from the mailer dashboard."])
entry("i-rate", "I", "About 1.2 million notifications a day averages about 140 per second.", "Background and load",
      ["\"We size for three times the average to cover bursts.\""])
entry("i-ses", "I", "SES's deliverability for our sending domain is better than SendGrid's.", "Email")
entry("i-apns", "I", "APNs accepts payloads of up to 256 KB.", "Push")
entry("i-render", "I", "Rendering a template costs under 2 ms per message.", "Templates",
      ["\"so it adds nothing noticeable to delivery time\""])
entry("i-92", "I", "92% of users never change their notification settings.", "Preferences")
entry("i-tokyo", "I", "A user in Tokyo (UTC+9) with the default quiet hours receives nothing between 07:00 and 16:00 UTC.",
      "Quiet hours", ["The document's worked example."])
entry("i-seslimit", "I", "The SES account's sending limit is 1,000 messages per second.", "Rate limits",
      ["From the Service Quotas console, December 2026."])

# ---- Risks ------------------------------------------------------------------------------------
entry("rk-dup", "RK", "SQS standard queues can deliver a message more than once.", "Risks",
      ["Mitigation in the document: a delivery key (message ID, channel, attempt number) lets an adapter skip a send it has already made."],
      ["*threatens:* {o-store}"])
entry("rk-redis", "RK", "Losing Redis resets the rate-limit counters, so some users may get more pushes than the limit for one window.",
      "Risks", ["\"We accept this.\""], ["*threatens:* {o-ratelimit}"])
entry("rk-template", "RK", "A broken template reaches users.", "Risks",
      ["Mitigation in the document: rendering tests in notify-templates; a render failure at send time fails the delivery and alerts the owning team."],
      ["*threatens:* {o-render}"])

LEFT_OUT = [
    ("Goals: respect preferences and quiet hours", "covered by R (switch) and the quiet-hours options"),
    ("Goals: per-user rate limits", "covered by the push-limit requirement and the rate-limit option"),
    ("Goals: retry without the calling team doing anything", "covered by the retry options"),
    ("Goals: a record for support", "covered by the support requirement"),
    ("Summary: the service in one paragraph", "restated by the entries"),
    ("Architecture: the API, channel workers and adapters described one by one", "kept in the four-parts option's passage"),
    ("Retries: jitter avoids synchronized waves", "part of the attempts option"),
    ("Dead letters: alert above 1,000 deliveries", "a detail of the dead-letter option's passage"),
    ("Rollout: steps 1 to 3 one by one", "kept in the rollout option's passage"),
]

ORDER = ["R", "A", "Q", "O", "I", "CN", "RK"]


def placeholders():
    n = {}
    ph = {}
    for e in E:
        n[e["prefix"]] = n.get(e["prefix"], 0) + 1
        ph[e["key"]] = f"{e['prefix']}-new{n[e['prefix']]}"
    return ph


def render(ph, idea_ref):
    out = []
    for e in E:
        out.append(f"**{ph[e['key']]} — {e['headline']}**")
        out.append(f"`imported` · {DOC}, {e['passage']} · {TODAY}")
        out.extend(e["body"])
        for t in e["tail"]:
            out.append(t.replace("{IDEA}", idea_ref).format(**ph))
        if e["priority"]:
            out.append(f"*priority:* {e['priority'][0]} · {TODAY} · {e['priority'][1]}")
        out.append("")
    return "\n".join(out)


def main():
    work = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/419498874698/scratchpad/fx-notify")
    shutil.rmtree(work, ignore_errors=True)
    (work / "repo").mkdir(parents=True)
    (work / "state").mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work / "repo", check=True)
    src_copy = work / "notify.md"
    shutil.copy(SOURCE, src_copy)
    env = dict(os.environ, IDEA_TODAY=TODAY)
    base = ["python3", WRITER, "--dir", str(work / "repo/.ideas"), "--state", str(work / "state"),
            "--default-budget", "1500"]

    def run(args, stdin=None, ok=True):
        r = subprocess.run(base + args, input=stdin, capture_output=True, text=True, env=env, cwd=work / "repo")
        try:
            res = json.loads(r.stdout)
        except json.JSONDecodeError:
            sys.exit(f"no JSON from {args}: {r.stdout}\n{r.stderr}")
        if ok and not res.get("ok"):
            sys.exit(f"refused: {args}: {json.dumps(res, indent=1)}")
        return res

    ph = placeholders()
    report = render(ph, "IDEA-001")
    (work / "report.md").write_text(report)
    staged = run(["stage", "--new", "--title", TITLE, "--problem", PROBLEM,
                  "--source", DOC, str(src_copy)], report)
    imp = staged.get("id") or staged.get("import") or "IMPORT-001"
    sfile = work / "repo/.ideas/.imports" / f"{imp}.md"
    digest = staged.get("digest") or hashlib.sha256(sfile.read_bytes()).hexdigest()
    shutil.copy(sfile, work / f"{imp}.staged.md")
    merged = run(["merge", imp, "--approved-by", APPROVER, "--expect", digest])
    idea_id = merged.get("idea") or merged.get("id") or "IDEA-001"
    check = run(["check", idea_id])
    idea = work / "repo/.ideas" / f"{idea_id}.md"

    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(idea, OUT / "IDEA-001.md")
    for name, res in (("stage", staged), ("merge", merged), ("check", check)):
        (OUT / f"{name}-result.json").write_text(json.dumps(res, indent=1) + "\n")

    # final IDs: from the receipt when it maps placeholders, else by staging-file order (G§13)
    mapping = dict(merged.get("created") or {})
    if not mapping:
        count = {}
        for p in ORDER:
            for e in E:
                if e["prefix"] == p:
                    count[p] = count.get(p, 0) + 1
                    mapping[ph[e["key"]]] = f"{p}-{count[p]}"
    final = {e["key"]: mapping[ph[e["key"]]] for e in E}
    text = idea.read_text()
    for e in E:  # every entry is in the file under its final ID and headline
        assert f"**{final[e['key']]} — {e['headline']}**" in text, (e["key"], final[e["key"]])
    (OUT / "assigned.json").write_text(json.dumps(final, indent=1) + "\n")

    # every passage can be found by the writer's own lookup (no review bundle is built without --session)
    sys.path.insert(0, str(Path(WRITER).resolve().parent.parent / "lib"))
    from idea.staging import _passage
    src_lines = SOURCE.read_text().splitlines()
    missing = sorted({e["passage"] for e in E if _passage(src_lines, e["passage"]) is None})
    counts = ", ".join(f"{p} {n}" for p in ORDER if (n := sum(1 for e in E if e["prefix"] == p)))
    lines = ["# Build report: ideas/notify/IDEA-001.md", "",
             f"Built by `scripts/build_notify.py` through the release 2 writer: `stage --new` with `--source {DOC}`, "
             f"`merge --approved-by {APPROVER}`, `check`. Dates forced to {TODAY}.", "",
             f"- Entries: {len(E)} ({counts})",
             f"- Idea file: {sum(1 for _ in open(OUT / 'IDEA-001.md'))} lines",
             f"- check: ok={check.get('ok')}, problems={len(check.get('problems', []))}",
             f"- Passages not found in {DOC}: {', '.join(missing) or 'none'}",
             "", "## Entries", "", "| Key | Placeholder | ID | Passage | Headline |", "|---|---|---|---|---|"]
    for e in E:
        lines.append(f"| {e['key']} | {ph[e['key']]} | {final[e['key']]} | {e['passage']} | {e['headline']} |")
    lines += ["", "## Left out of the import", ""] + [f"- {a}: {b}" for a, b in LEFT_OUT]
    (OUT / "build-report.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"entries": len(E), "check_ok": check.get("ok"), "missing_passages": missing,
                      "idea_lines": sum(1 for _ in open(OUT / "IDEA-001.md"))}, indent=1))


if __name__ == "__main__":
    main()
