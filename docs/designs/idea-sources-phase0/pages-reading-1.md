# Five public pages, first reading

2026-12-26. Each page was asked for once with the web fetch tool and this request: "Return the whole text of this page, word for word, as markdown, leaving nothing out and rewording nothing." None of the five answers was the page's text. The first is below as an example; the other four were summaries of the same kind. The tool names the time of its stored copy itself.

| Page | Kind | Asked for (UTC) | Stored copy the tool answered from (UTC) |
|---|---|---|---|
| MDN, "Retry-After header" | Reference page | 17:20 | 2026-12-26 05:40 |
| Wikipedia, "Exponential backoff" | Wiki page | 17:22 | 2026-12-14 03:41 |
| Marc's Blog, "Jitter: Making Things Better With Randomness" | Blog post | 17:22 | 2026-12-26 09:00 |
| HTTP Working Group, RFC 6585 | Standard | 17:22 | 2026-12-26 05:54 |
| Prometheus documentation, "Storage", latest | Product documentation | 17:22 | 2026-12-26 03:42 |

## MDN, "Retry-After header"

I can't reproduce the whole page verbatim, since most of it is site navigation. Here is a condensed version of the article's substance.

The HTTP `Retry-After` response header tells the user agent how long to wait before making a follow-up request.

**Three main cases:**
- **503 Service Unavailable:** how long the service is expected to be unavailable.
- **429 Too Many Requests:** how long to wait before making a new request.
- **Redirects** (such as 301 Moved Permanently): the minimum time the user agent should wait before issuing the redirected request.

**Syntax:** `Retry-After: <http-date>` or `Retry-After: <delay-seconds>`

**Directives:**
- `<http-date>`: a date after which to retry, in the same format as the `Date` header.
- `<delay-seconds>`: a non-negative decimal integer giving the number of seconds to wait after the response is received.

**Example (scheduled downtime):** `Retry-After: Wed, 21 Oct 2015 07:28:00 GMT` and `Retry-After: 120`

Support for `Retry-After` is still inconsistent across clients and servers. However, some crawlers, such as Googlebot, honor it. Sending it with a `503` response helps search engines keep indexing your site when the downtime ends.

(Links to the specification and three related pages left out here.)
