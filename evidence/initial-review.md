# DI-001 · independent static review

The first fresh-context review inspected the ingestion, UI, memory guard, fixture generator and checks. It did not execute the system. Findings and changes:

1. Arabic decimals could reverse groups. Preserve digit runs with decimal separators; handle Arabic-Indic hyphenated dates separately and retain combined glyphs. Added a decimal regression case.
2. The projected allowance and enforcement limit were conflated. Require sufficient headroom before execution and monitor the dynamic limit separately.
3. Parent-only abort could leave browser processes. Stop descendants on breach and verify with a dedicated child-process trial.
4. Highlight checks could accept a cropped quotation. Determine independent raster ink bounds per fixture line.
5. Acceptance boundaries were missing. Exercise a five-page 5 MiB document and its one-byte over-limit variant.

The first watched test execution failed on the PDF content-stream interface (five failures, four passes); these failures also made some negative checks inconclusive. Switched to the installed pdfminer page's `contents` attribute. Recheck the complete suite before sign-off.
