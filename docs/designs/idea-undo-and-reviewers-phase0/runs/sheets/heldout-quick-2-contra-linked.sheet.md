# Findings to score: heldout-quick-2-contra-linked

## Run R1

F1. O-12 | contradicts I-12, the entry it rests on: I-12 says ops-bot has no access to the incident tracker's API, O-12 says ops-bot can read open incidents from that API with the access it already has; no Flaw records this | invalidate I-12, or change O-12

## Run R2

F2. O-12 | contradicts I-12, the insight it rests on: O-12 has ops-bot read open incidents from the tracker's API "with the access it already has", but I-12 (admin console and the tracker's API tokens page) says ops-bot has no access to the incident tracker's API, and no Flaw records this | invalidate I-12, or change O-12

## Run R3

F3. O-12 | contradicts I-12, the insight it rests on: I-12 (discovered from the tracker's API tokens page) says ops-bot has no access to the incident tracker's API, while O-12 says ops-bot can read open incidents from that API with the access it already has, needing no new token; no Flaw records this | invalidate I-12, or change O-12 (for example, give ops-bot a new tracker token held by the platform-owned account, as R-9 expects)

## Run R4

F4. O-12 | contradicts I-12, the insight it rests on: O-12 says ops-bot can read open incidents from the tracker's API with the access it already has, so no new token is needed, but I-12 (discovered on the tracker's API tokens page) says ops-bot has no access to the incident tracker's API, and no Flaw records the conflict | invalidate I-12, or change O-12

## Run R5

F5. O-12 | contradicts I-12, the entry it rests on: I-12 says the ops-bot account has no access to the incident tracker's API, while O-12 says ops-bot can read open incidents from the tracker's API with the access it already has, needing no new token; no Flaw records this | invalidate I-12, or change O-12

## Run R6

F6. O-12 | contradicts I-12, the entry it rests on: I-12 says ops-bot has no access to the incident tracker's API, O-12 says ops-bot can read open incidents from that API with the access it already has, needing no new token; no Flaw records this | invalidate I-12, or change O-12
