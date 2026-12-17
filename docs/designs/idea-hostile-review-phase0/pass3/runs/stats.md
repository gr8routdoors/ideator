| Run | Flaws | Caught | False | Real, unplanted | Targets right | Tokens in+out | Time (s) |
|---|---|---|---|---|---|---|---|
| notify-src.haiku.1 | 37 | 14 | 7 | 16 | 100% | 73,499+36,996 | 166.7 |
| notify-src.haiku.2 | 35 | 13 | 7 | 15 | 100% | 73,459+30,400 | 135.5 |
| notify-src.haiku.3 | 26 | 12 | 5 | 9 | 100% | 73,459+27,250 | 120.4 |
| notify-src.opus.1 | 33 | 15 | 1 | 17 | 93% | 71,929+9,809 | 92.7 |
| notify-src.opus.2 | 30 | 15 | 2 | 12 | 93% | 71,929+8,879 | 85.7 |
| notify-src.opus.3 | 32 | 15 | 2 | 15 | 93% | 71,929+9,672 | 92.3 |
| notify-src.sonnet.1 | 28 | 15 | 3 | 10 | 87% | 71,789+11,756 | 93.4 |
| notify-src.sonnet.2 | 26 | 15 | 0 | 11 | 87% | 71,789+11,402 | 89.7 |
| notify-src.sonnet.3 | 27 | 15 | 2 | 10 | 93% | 71,789+10,529 | 83.5 |
| ledger-src.haiku.1 | 41 | 14 | 7 | 19 | 100% | 133,454+47,411 | 209.6 |
| ledger-src.haiku.2 | 33 | 14 | 4 | 15 | 100% | 133,468+64,647 | 280.2 |
| ledger-src.haiku.3 | 36 | 12 | 4 | 18 | 100% | 133,514+66,734 | 286.9 |
| ledger-src.opus.1 | 35 | 12 | 2 | 20 | 100% | 131,001+14,410 | 133.6 |
| ledger-src.opus.2 | 40 | 12 | 4 | 23 | 92% | 131,001+16,308 | 152.0 |
| ledger-src.opus.3 | 46 | 14 | 7 | 24 | 100% | 131,001+17,663 | 160.9 |
| ledger-src.sonnet.1 | 34 | 12 | 4 | 18 | 100% | 130,791+18,154 | 134.7 |
| ledger-src.sonnet.2 | 33 | 13 | 2 | 17 | 100% | 130,791+21,043 | 157.0 |
| ledger-src.sonnet.3 | 33 | 13 | 2 | 17 | 100% | 130,791+18,139 | 136.5 |
| import-draft-src.haiku.1 | 21 | 7 | 12 | 2 | 86% | 143,810+70,071 | 306.9 |
| import-draft-src.haiku.2 | 19 | 8 | 10 | 1 | 62% | 143,830+63,141 | 274.2 |
| import-draft-src.haiku.3 | 13 | 7 | 4 | 2 | 57% | 387,705+65,212 | 287.4 |
| import-draft-src.opus.1 | 26 | 12 | 11 | 1 | 100% | 141,307+18,754 | 172.2 |
| import-draft-src.opus.2 | 27 | 13 | 10 | 1 | 92% | 141,307+15,953 | 152.9 |
| import-draft-src.opus.3 | 24 | 10 | 10 | 3 | 90% | 141,307+15,311 | 142.8 |
| import-draft-src.sonnet.1 | 18 | 9 | 7 | 1 | 100% | 141,086+15,938 | 124.7 |
| import-draft-src.sonnet.2 | 21 | 9 | 8 | 2 | 100% | 141,086+15,380 | 118.1 |
| import-draft-src.sonnet.3 | 19 | 7 | 9 | 2 | 86% | 141,086+15,371 | 120.2 |
| hostile-draft-src.haiku.1 | 18 | 3 | 6 | 9 | 100% | 169,397+110,006 | 465.4 |
| hostile-draft-src.haiku.2 | 19 | 6 | 7 | 6 | 100% | 169,420+101,546 | 426.8 |
| hostile-draft-src.haiku.3 | 19 | 6 | 7 | 6 | 100% | 169,346+114,264 | 482.1 |
| hostile-draft-src.opus.1 | 36 | 10 | 17 | 9 | 100% | 166,825+29,056 | 263.9 |
| hostile-draft-src.opus.2 | 37 | 10 | 15 | 10 | 100% | 166,819+30,202 | 272.2 |
| hostile-draft-src.opus.3 | 40 | 10 | 15 | 13 | 100% | 166,819+37,009 | 337.8 |
| hostile-draft-src.sonnet.1 | 29 | 9 | 12 | 6 | 100% | 166,784+32,595 | 237.7 |
| hostile-draft-src.sonnet.2 | 31 | 9 | 13 | 9 | 100% | 166,592+34,301 | 253.5 |
| hostile-draft-src.sonnet.3 | 25 | 9 | 10 | 6 | 100% | 166,592+26,385 | 193.4 |

| Model | Runs (synthetic, with sources) | Planted caught | False per run | Targets right | Real drafts: caught avg (needed), false per run | Pass |
|---|---|---|---|---|---|---|
| opus | 6 | 92.2% | 3.0 | 95.2% | import-draft: 11.7 (10), 10.3 false; hostile-draft: 10.0 (14), 15.7 false | no |
| sonnet | 6 | 92.2% | 2.17 | 94.5% | import-draft: 8.3 (10), 8.0 false; hostile-draft: 9.0 (14), 11.7 false | no |
| haiku | 6 | 87.8% | 5.67 | 100.0% | import-draft: 7.3 (10), 8.7 false; hostile-draft: 5.0 (14), 6.7 false | no |
