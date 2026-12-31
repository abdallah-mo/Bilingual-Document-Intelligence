# DI-001 · acceptance evidence

Windows 11, Python 3.12 x64 virtual environment; see `environment.json` and `../requirements.lock`. The local verification command was `.\.venv\Scripts\python.exe -X utf8 verify.py` (exit 0). `pip check` found no broken requirements. Tests were executed on synthetic material only. The test server closed after the run.

| Gate | Evidence |
|---|---|
| AT-001 | Chrome uploaded all three bilingual PDFs, each containing two pages. |
| AT-002 | Page-specific expected lines, additional three-page document, and browser image page labels matched. |
| AT-003 | The agent visually checked all six `DEV-*-p*.png` screenshots against the reference strings and page renderings. Two browser range checks verify ID placement. Independent human sign-off remains outstanding. |
| AT-004 | All 23 selections changed the page preview. Rendered highlight differences covered full line ink within the expected row band. |
| AT-005 | All 23 logical lines matched `fixtures/gold.json` using NFC comparison only. Separate regressions cover Arabic decimals and times, including a generated PDF with an Arabic-Indic time. |
| AT-006 | 14 invalid and unsupported input cases, including encrypted, truncated, hidden and overlapping content. The five-page, 5 MiB boundary passed; another byte was rejected. |
| AT-007 | A valid first page followed by blank or raster-containing content raised a document error. No partial document was returned. |
| AT-008 | `browser.json`, `memory.csv`, `summary.json`, `tests.xml`: no non-loopback Python or browser requests observed, no page errors, monitored browser-inclusive trial within dynamic limits. Forced breach tested in a subprocess. |

## Visual notes

- DEV-001: the Arabic title and fee remain legible within the highlighted rows. The English ID, amount and ISO date retain their ordering.
- DEV-002: the browser's page prefix previously displaced B-42. Unicode isolation restored its position to the left of the Arabic label. The physical source and extracted line display the Arabic-Indic date consistently; logical text is `٢٠٢٦-١١-٢٥`.
- DEV-003: C-08 and C-80 remain distinct. Both dates and the Arabic negation `لا توجد رسوم` are retained.

The scope is three controlled PDFs and targeted negative cases. The socket audit and browser interception are application-level checks. Screenshots and logs are local review artifacts; review identifying environment metadata and font redistribution terms before any publication.
