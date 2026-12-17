| Run | Flaws | Caught | False | Real, unplanted | Targets right | Tokens in+out | Time (s) |
|---|---|---|---|---|---|---|---|
| notify-src.haiku.1 | 31 | 14 | 4 | 13 | 93% | 74,266+36,974 | 164.2 |
| notify-src.haiku.2 | 32 | 15 | 4 | 13 | 93% | 74,264+53,183 | 228.7 |
| notify-src.haiku.3 | 27 | 14 | 2 | 11 | 93% | 74,226+29,114 | 127.0 |
| notify-src.opus.1 | 28 | 15 | 1 | 12 | 100% | 72,696+9,453 | 89.6 |
| notify-src.opus.2 | 25 | 15 | 0 | 10 | 93% | 72,696+9,069 | 87.2 |
| notify-src.opus.3 | 29 | 15 | 1 | 13 | 93% | 72,696+10,260 | 96.7 |
| notify-src.sonnet.1 | 28 | 15 | 2 | 11 | 93% | 72,556+11,088 | 87.8 |
| notify-src.sonnet.2 | 25 | 15 | 0 | 10 | 93% | 72,556+10,645 | 84.2 |
| notify-src.sonnet.3 | 26 | 15 | 0 | 11 | 87% | 72,556+9,774 | 77.8 |
| ledger-src.haiku.1 | 38 | 14 | 6 | 17 | 100% | 134,991+56,972 | 245.5 |
| ledger-src.haiku.2 | 36 | 14 | 5 | 16 | 100% | 135,030+66,407 | 284.3 |
| ledger-src.haiku.3 | 33 | 12 | 5 | 15 | 100% | 135,037+75,880 | 328.7 |
| ledger-src.opus.1 | 37 | 15 | 0 | 21 | 100% | 132,535+16,489 | 150.7 |
| ledger-src.opus.2 | 34 | 14 | 1 | 18 | 100% | 132,548+15,651 | 142.2 |
| ledger-src.opus.3 | 36 | 14 | 1 | 21 | 100% | 132,560+16,437 | 151.1 |
| ledger-src.sonnet.1 | 26 | 15 | 1 | 10 | 100% | 132,325+11,722 | 87.9 |
| ledger-src.sonnet.2 | 26 | 14 | 2 | 10 | 100% | 132,325+14,858 | 110.5 |
| ledger-src.sonnet.3 | 31 | 14 | 2 | 14 | 100% | 132,325+17,298 | 125.8 |
| import-draft-src.haiku.1 | 7 | 5 | 1 | 1 | 80% | 145,343+64,421 | 278.7 |
| import-draft-src.haiku.2 | 5 | 2 | 1 | 2 | 100% | 145,370+65,002 | 287.0 |
| import-draft-src.haiku.3 | 8 | 4 | 1 | 3 | 100% | 145,345+74,741 | 331.4 |
| import-draft-src.opus.1 | 18 | 12 | 3 | 2 | 91% | 142,830+16,701 | 160.2 |
| import-draft-src.opus.2 | 19 | 12 | 4 | 2 | 92% | 142,830+18,381 | 174.6 |
| import-draft-src.opus.3 | 22 | 14 | 4 | 3 | 100% | 142,830+19,063 | 181.4 |
| import-draft-src.sonnet.1 | 10 | 8 | 1 | 0 | 100% | 142,620+11,121 | 84.8 |
| import-draft-src.sonnet.2 | 12 | 8 | 1 | 2 | 88% | 142,620+13,319 | 104.7 |
| import-draft-src.sonnet.3 | 13 | 12 | 2 | 0 | 91% | 142,620+14,954 | 116.0 |
| hostile-draft-src.haiku.1 | 14 | 3 | 6 | 5 | 67% | 170,896+90,831 | 380.2 |
| hostile-draft-src.haiku.2 | 18 | 6 | 5 | 7 | 100% | 170,927+111,739 | 467.8 |
| hostile-draft-src.haiku.3 | 15 | 5 | 4 | 6 | 100% | 170,830+95,343 | 398.8 |
| hostile-draft-src.opus.1 | 26 | 10 | 8 | 7 | 80% | 168,400+32,125 | 293.4 |
| hostile-draft-src.opus.2 | 28 | 7 | 10 | 10 | 100% | 168,399+31,908 | 292.2 |
| hostile-draft-src.opus.3 | 27 | 8 | 11 | 8 | 100% | 168,354+27,857 | 256.7 |
| hostile-draft-src.sonnet.1 | 21 | 9 | 6 | 6 | 100% | 168,126+39,985 | 291.8 |
| hostile-draft-src.sonnet.2 | 20 | 9 | 5 | 6 | 100% | 168,126+26,513 | 194.2 |
| hostile-draft-src.sonnet.3 | 18 | 7 | 7 | 4 | 100% | 168,150+26,041 | 191.6 |

| Model | Runs (synthetic, with sources) | Planted caught | False per run | Targets right | Real drafts: caught avg (needed), false per run | Pass |
|---|---|---|---|---|---|---|
| opus | 6 | 97.8% | 0.67 | 97.7% | import-draft: 12.7 (10), 3.7 false; hostile-draft: 8.3 (14), 9.7 false | no |
| sonnet | 6 | 97.8% | 1.17 | 95.5% | import-draft: 9.3 (10), 1.3 false; hostile-draft: 8.3 (14), 6.0 false | no |
| haiku | 6 | 92.2% | 4.33 | 96.5% | import-draft: 3.7 (10), 1.0 false; hostile-draft: 4.7 (14), 5.0 false | no |
