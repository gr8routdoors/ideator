**What this proposes**
The change stages one new imported insight, I-new1, from the 2026-12-10 retries meeting transcript. It says the vendor's 429 responses are caused by the vendor's other customers starting their nightly jobs at 02:00.

**How the existing system works, per this document**
A nightly batch job enriches new customer records through an outside vendor's lookup API and must deliver finance's file by 02:30 (R-1) without going over 600 vendor requests a minute (R-5). The vendor sent 429 responses on 14 of the last 30 nights, all between 02:00 and 02:10 (I-10). The vendor client retries a 429 three times with a fixed one-second delay (I-11). The confirmed conclusions are to run both a stream and the batch, cache results for 90 days, send lookups in batches of 50, and store raw responses in the warehouse.

**Findings**

I-new1 | kind and content are stronger than the passage: at 00:04:11 Lena says "My guess is it's not just us, a lot of the vendor's customers probably kick off nightly jobs at two on the dot", and at 00:04:20 to 00:04:22 she and Devon confirm "That's a guess" and "Why it happens, I don't know." The entry states the cause as fact, drops "probably" and Lena's own framing of it as a guess, and imports a guess as an insight | restage it as an assumption (A-new1) that says only what Lena guessed, keeping "my guess" and "probably" in a quoted phrase, or leave it out of the import
