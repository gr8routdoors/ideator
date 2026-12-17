| Run | Flaws | Caught | False | Real, unplanted | Targets right | Tokens in+out | Time (s) |
|---|---|---|---|---|---|---|---|
| notify-src.haiku.1 | 26 | 14 | 3 | 9 | 100% | 72,229+38,050 | 167.5 |
| notify-src.haiku.2 | 29 | 15 | 4 | 10 | 100% | 72,214+33,411 | 146.6 |
| notify-src.haiku.3 | 32 | 14 | 5 | 13 | 100% | 72,249+34,441 | 153.3 |
| notify-src.opus.1 | 31 | 15 | 1 | 15 | 100% | 70,599+9,013 | 87.4 |
| notify-src.opus.2 | 31 | 14 | 1 | 16 | 100% | 70,599+8,707 | 81.6 |
| notify-src.opus.3 | 30 | 15 | 0 | 15 | 100% | 70,599+9,427 | 91.7 |
| notify-src.sonnet.1 | 27 | 15 | 2 | 10 | 93% | 70,459+10,262 | 82.3 |
| notify-src.sonnet.2 | 26 | 15 | 1 | 10 | 87% | 70,459+8,810 | 69.2 |
| notify-src.sonnet.3 | 32 | 15 | 3 | 14 | 93% | 70,459+11,254 | 88.9 |
| ledger-src.haiku.1 | 28 | 13 | 4 | 10 | 100% | 130,936+46,259 | 197.8 |
| ledger-src.haiku.2 | 26 | 15 | 3 | 8 | 93% | 131,054+39,425 | 170.4 |
| ledger-src.haiku.3 | 32 | 12 | 2 | 16 | 100% | 130,862+48,531 | 209.3 |
| ledger-src.opus.1 | 38 | 15 | 5 | 17 | 93% | 128,334+14,037 | 130.9 |
| ledger-src.opus.2 | 36 | 14 | 2 | 19 | 93% | 128,334+14,294 | 130.0 |
| ledger-src.opus.3 | 33 | 14 | 0 | 19 | 100% | 128,334+13,787 | 127.0 |
| ledger-src.sonnet.1 | 28 | 14 | 3 | 11 | 100% | 128,124+13,463 | 100.6 |
| ledger-src.sonnet.2 | 28 | 14 | 1 | 13 | 100% | 128,124+14,483 | 108.3 |
| ledger-src.sonnet.3 | 32 | 14 | 3 | 14 | 93% | 128,124+15,363 | 112.3 |
| import-draft-src.haiku.1 | 21 | 8 | 9 | 2 | 88% | 141,342+65,392 | 283.7 |
| import-draft-src.haiku.2 | 15 | 4 | 9 | 2 | 100% | 141,138+50,428 | 217.9 |
| import-draft-src.haiku.3 | 23 | 6 | 12 | 1 | 83% | 141,271+70,488 | 305.0 |
| import-draft-src.opus.1 | 35 | 10 | 20 | 2 | 80% | 138,640+17,397 | 163.2 |
| import-draft-src.opus.2 | 37 | 11 | 17 | 4 | 100% | 138,640+17,994 | 168.9 |
| import-draft-src.opus.3 | 27 | 7 | 16 | 3 | 86% | 188,773+15,935 | 148.1 |
| import-draft-src.sonnet.1 | 15 | 5 | 8 | 1 | 80% | 138,419+13,468 | 101.8 |
| import-draft-src.sonnet.2 | 22 | 9 | 10 | 1 | 89% | 138,419+18,705 | 140.4 |
| import-draft-src.sonnet.3 | 19 | 7 | 8 | 4 | 83% | 138,419+17,965 | 137.5 |
| hostile-draft-src.haiku.1 | 20 | 7 | 7 | 6 | 86% | 166,800+83,919 | 361.2 |
| hostile-draft-src.haiku.2 | 25 | 7 | 11 | 6 | 100% | 166,835+101,522 | 432.0 |
| hostile-draft-src.haiku.3 | 15 | 4 | 5 | 6 | 100% | 166,823+61,974 | 267.1 |
| hostile-draft-src.opus.1 | 39 | 8 | 23 | 7 | 100% | 164,152+32,771 | 293.1 |
| hostile-draft-src.opus.2 | 31 | 12 | 11 | 8 | 100% | 164,152+31,395 | 283.5 |
| hostile-draft-src.opus.3 | 39 | 11 | 16 | 10 | 100% | 164,158+33,808 | 312.0 |
| hostile-draft-src.sonnet.1 | 23 | 10 | 7 | 5 | 100% | 163,925+29,685 | 218.8 |
| hostile-draft-src.sonnet.2 | 24 | 9 | 10 | 4 | 100% | 163,925+30,808 | 221.8 |
| hostile-draft-src.sonnet.3 | 26 | 11 | 10 | 5 | 100% | 164,117+38,932 | 282.3 |

| Model | Runs (synthetic, with sources) | Planted caught | False per run | Targets right | Real drafts: caught avg (needed), false per run | Pass |
|---|---|---|---|---|---|---|
| opus | 6 | 96.7% | 1.5 | 97.7% | import-draft: 9.3 (10), 17.7 false; hostile-draft: 10.3 (14), 16.7 false | no |
| sonnet | 6 | 96.7% | 2.17 | 94.3% | import-draft: 7.0 (10), 8.7 false; hostile-draft: 10.0 (14), 9.0 false | no |
| haiku | 6 | 92.2% | 3.5 | 98.8% | import-draft: 6.0 (10), 10.0 false; hostile-draft: 6.0 (14), 7.7 false | no |
