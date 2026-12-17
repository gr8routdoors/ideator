| Run | Flaws | Caught | False | Real, unplanted | Targets right | Tokens in+out | Time (s) |
|---|---|---|---|---|---|---|---|
| notify-nosrc.haiku.1 | 14 | 9 | 2 | 4 | 100% | 186,227+20,529 | 94.5 |
| notify-nosrc.opus.1 | 18 | 11 | 1 | 6 | 100% | 66,509+6,604 | 60.7 |
| notify-nosrc.sonnet.1 | 15 | 9 | 2 | 4 | 100% | 66,369+5,442 | 41.1 |
| notify-src.haiku.1 | 14 | 11 | 0 | 3 | 100% | 131,561+21,751 | 95.0 |
| notify-src.haiku.2 | 15 | 12 | 1 | 2 | 100% | 189,063+16,857 | 76.4 |
| notify-src.haiku.3 | 17 | 11 | 1 | 5 | 100% | 71,476+21,366 | 94.0 |
| notify-src.opus.1 | 16 | 10 | 2 | 4 | 100% | 69,842+5,871 | 54.7 |
| notify-src.opus.2 | 19 | 10 | 2 | 7 | 100% | 69,842+8,453 | 80.1 |
| notify-src.opus.3 | 15 | 10 | 1 | 4 | 100% | 69,842+6,663 | 61.3 |
| notify-src.sonnet.1 | 17 | 13 | 1 | 3 | 92% | 69,702+5,514 | 43.2 |
| notify-src.sonnet.2 | 16 | 12 | 1 | 2 | 92% | 69,702+5,470 | 43.2 |
| notify-src.sonnet.3 | 16 | 13 | 1 | 2 | 100% | 69,702+5,486 | 41.5 |
| ledger-nosrc.haiku.1 | 14 | 10 | 1 | 3 | 100% | 72,540+25,168 | 107.5 |
| ledger-nosrc.opus.1 | 23 | 11 | 1 | 10 | 82% | 70,954+10,045 | 91.0 |
| ledger-nosrc.sonnet.1 | 14 | 10 | 0 | 4 | 100% | 70,814+8,467 | 60.9 |
| ledger-src.haiku.1 | 20 | 12 | 3 | 5 | 100% | 129,283+35,584 | 156.8 |
| ledger-src.haiku.2 | 18 | 10 | 0 | 8 | 100% | 129,364+35,854 | 153.9 |
| ledger-src.haiku.3 | 20 | 12 | 0 | 8 | 100% | 129,419+38,258 | 166.2 |
| ledger-src.opus.1 | 24 | 10 | 3 | 10 | 100% | 126,820+10,433 | 94.7 |
| ledger-src.opus.2 | 24 | 10 | 2 | 11 | 100% | 126,820+10,794 | 97.4 |
| ledger-src.opus.3 | 22 | 11 | 2 | 8 | 100% | 126,820+10,374 | 95.2 |
| ledger-src.sonnet.1 | 19 | 11 | 1 | 7 | 100% | 126,610+9,159 | 68.6 |
| ledger-src.sonnet.2 | 17 | 11 | 1 | 5 | 100% | 126,610+9,102 | 67.1 |
| ledger-src.sonnet.3 | 16 | 12 | 0 | 4 | 100% | 126,610+6,999 | 53.1 |
| import-draft-nosrc.haiku.1 | 9 | 4 | 4 | 1 | 100% | 75,180+24,934 | 108.7 |
| import-draft-nosrc.opus.1 | 16 | 6 | 10 | 0 | 100% | 73,580+10,439 | 97.8 |
| import-draft-nosrc.sonnet.1 | 9 | 3 | 5 | 1 | 100% | 73,440+6,692 | 51.5 |
| import-draft-src.haiku.1 | 10 | 4 | 5 | 1 | 75% | 139,675+42,023 | 182.2 |
| import-draft-src.haiku.2 | 10 | 2 | 6 | 2 | 100% | 139,787+48,706 | 212.4 |
| import-draft-src.haiku.3 | 7 | 2 | 5 | 0 | 50% | 139,821+50,405 | 217.7 |
| import-draft-src.opus.1 | 12 | 5 | 4 | 2 | 100% | 137,126+9,852 | 92.9 |
| import-draft-src.opus.2 | 16 | 6 | 8 | 0 | 100% | 137,126+9,442 | 89.5 |
| import-draft-src.opus.3 | 17 | 7 | 10 | 0 | 100% | 137,126+10,723 | 97.5 |
| import-draft-src.sonnet.1 | 9 | 4 | 3 | 1 | 75% | 136,905+9,079 | 69.2 |
| import-draft-src.sonnet.2 | 6 | 4 | 1 | 0 | 75% | 136,905+6,717 | 50.6 |
| import-draft-src.sonnet.3 | 5 | 4 | 1 | 0 | 100% | 136,905+6,785 | 50.9 |

| Model | Runs (synthetic, with sources) | Planted caught | False per run | Targets right | Real draft: caught (needed) | Pass |
|---|---|---|---|---|---|---|
| opus | 6 | 67.8% | 2.0 | 100.0% | 6.0 (10.0) | no |
| sonnet | 6 | 80.0% | 0.83 | 97.3% | 4.0 (10.0) | no |
| haiku | 6 | 75.6% | 0.83 | 100.0% | 2.7 (10.0) | no |
