| Run | Flaws | Caught | False | Real, unplanted | Targets right | Tokens in+out | Time (s) |
|---|---|---|---|---|---|---|---|
| notify-src.haiku.1 | 29 | 14 | 3 | 12 | 100% | 74,339+31,383 | 137.9 |
| notify-src.haiku.2 | 29 | 14 | 3 | 12 | 86% | 74,382+42,519 | 188.0 |
| notify-src.haiku.3 | 32 | 15 | 4 | 13 | 100% | 74,380+50,279 | 219.3 |
| notify-src.opus.1 | 31 | 15 | 1 | 15 | 100% | 72,809+10,176 | 97.3 |
| notify-src.opus.2 | 30 | 15 | 2 | 13 | 93% | 72,809+10,029 | 95.5 |
| notify-src.opus.3 | 25 | 15 | 0 | 10 | 93% | 72,809+8,677 | 83.1 |
| notify-src.sonnet.1 | 28 | 15 | 1 | 12 | 87% | 72,669+10,743 | 85.3 |
| notify-src.sonnet.2 | 27 | 14 | 2 | 11 | 100% | 72,669+10,675 | 84.8 |
| notify-src.sonnet.3 | 28 | 15 | 1 | 12 | 93% | 72,669+12,332 | 99.1 |
| ledger-src.haiku.1 | 28 | 14 | 1 | 12 | 100% | 135,173+41,143 | 179.9 |
| ledger-src.haiku.2 | 37 | 14 | 6 | 16 | 100% | 135,214+73,634 | 311.9 |
| ledger-src.haiku.3 | 31 | 15 | 1 | 15 | 100% | 135,148+37,798 | 162.1 |
| ledger-src.opus.1 | 33 | 15 | 1 | 17 | 100% | 132,761+14,245 | 129.2 |
| ledger-src.opus.2 | 39 | 14 | 2 | 22 | 100% | 132,761+16,139 | 149.6 |
| ledger-src.opus.3 | 43 | 15 | 2 | 25 | 100% | 132,761+19,826 | 182.4 |
| ledger-src.sonnet.1 | 32 | 14 | 3 | 15 | 100% | 132,551+17,154 | 126.6 |
| ledger-src.sonnet.2 | 31 | 14 | 2 | 15 | 100% | 132,551+16,657 | 124.3 |
| ledger-src.sonnet.3 | 39 | 14 | 5 | 19 | 100% | 132,551+17,368 | 131.8 |
| import-draft-src.haiku.1 | 12 | 7 | 2 | 2 | 71% | 145,596+70,483 | 312.0 |
| import-draft-src.haiku.2 | 11 | 6 | 3 | 2 | 100% | 145,570+71,056 | 310.5 |
| import-draft-src.haiku.3 | 13 | 7 | 5 | 1 | 86% | 145,575+72,388 | 314.5 |
| import-draft-src.opus.1 | 24 | 12 | 6 | 3 | 92% | 143,056+17,494 | 165.0 |
| import-draft-src.opus.2 | 25 | 11 | 8 | 4 | 91% | 143,056+25,243 | 240.8 |
| import-draft-src.opus.3 | 22 | 12 | 5 | 3 | 92% | 143,056+16,711 | 158.0 |
| import-draft-src.sonnet.1 | 13 | 9 | 1 | 1 | 88% | 142,846+13,295 | 105.1 |
| import-draft-src.sonnet.2 | 16 | 10 | 1 | 3 | 100% | 142,846+16,401 | 127.0 |
| import-draft-src.sonnet.3 | 17 | 9 | 3 | 3 | 100% | 142,846+15,701 | 122.8 |
| hostile-draft-src.haiku.1 | 15 | 4 | 4 | 7 | 100% | 171,088+92,604 | 389.4 |
| hostile-draft-src.haiku.2 | 15 | 7 | 4 | 3 | 100% | 171,115+94,865 | 395.5 |
| hostile-draft-src.haiku.3 | 9 | 3 | 3 | 3 | 100% | 171,054+59,841 | 255.4 |
| hostile-draft-src.opus.1 | 35 | 9 | 14 | 9 | 100% | 168,578+28,527 | 259.1 |
| hostile-draft-src.opus.2 | 32 | 10 | 9 | 10 | 100% | 168,578+30,605 | 274.6 |
| hostile-draft-src.opus.3 | 27 | 9 | 9 | 9 | 100% | 168,629+35,174 | 319.9 |
| hostile-draft-src.sonnet.1 | 20 | 8 | 5 | 6 | 100% | 168,544+27,443 | 200.6 |
| hostile-draft-src.sonnet.2 | 24 | 9 | 7 | 7 | 100% | 168,544+36,775 | 268.1 |
| hostile-draft-src.sonnet.3 | 16 | 7 | 3 | 6 | 100% | 168,544+25,940 | 189.6 |

| Model | Runs (synthetic, with sources) | Planted caught | False per run | Targets right | Real drafts: caught avg (needed), false per run | Pass |
|---|---|---|---|---|---|---|
| opus | 6 | 98.9% | 1.33 | 97.7% | import-draft: 11.7 (10), 6.3 false; hostile-draft: 9.3 (14), 10.7 false | no |
| sonnet | 6 | 95.6% | 2.33 | 96.7% | import-draft: 9.3 (10), 1.7 false; hostile-draft: 8.0 (14), 5.0 false | no |
| haiku | 6 | 95.6% | 3.0 | 97.7% | import-draft: 6.7 (10), 3.3 false; hostile-draft: 4.7 (14), 3.7 false | no |
