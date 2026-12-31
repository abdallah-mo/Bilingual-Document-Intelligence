# DocIntel AI · DI-001

Local inspection of **trusted synthetic** bilingual digital PDFs. This ticket covers upload, physical page numbering, text inspection and highlighting. Use only the supplied trial files or equivalent synthetic material. There is no OCR, question answering, remote model or persistent index.

## Local Windows trial

Use Windows x64, Git, and 64-bit Python 3.12 (tested with 3.12.10). The automated browser check uses an installed Chrome with a fresh temporary profile. Generating test documents requires Windows Arial with Arabic support. Clone and install once with network access. The viewer runs offline. Allow at least 2 GiB of available physical memory before starting.

```powershell
git clone https://github.com/abdallah-mo/Bilingual-Document-Intelligence.git
cd Bilingual-Document-Intelligence
py -3.12 -X utf8 audit.py --check
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.lock
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 app.py
```

Open `http://127.0.0.1:7860`, choose a PDF under `fixtures`, and select an extracted line to display the source page. Stop with Ctrl+C. The interactive server watches its process tree; the user's separate browser is outside that tree. The acceptance harness launches and monitors its own browser.

## Lightweight CI

On pushes and pull requests to `main`, [GitHub Actions](.github/workflows/di-001.yml) checks the tracked file list and SHA-256 hashes, then runs the synthetic ingestion suite on Windows using the test subset of the locked dependencies. The tests exercise extraction, Arabic and English line order, physical pages, highlight bounds, invalid PDFs, and the memory guard. No model, private document, Chrome session or benchmark upload is required.

To repeat the checks from the repository root after setup:

```powershell
.\.venv\Scripts\python.exe -X utf8 audit.py --check
.\.venv\Scripts\python.exe -X utf8 -m pytest -q tests/ingestion
```

## Full local verification

Use a **disposable checkout** for these commands: they replace the synthetic PDFs, screenshots, test reports and checksums. Run each command only if the preceding command succeeded. The included PDFs are ready to use; skip the first command to test their exact published bytes.

```powershell
.\.venv\Scripts\python.exe -X utf8 fixtures/build.py
.\.venv\Scripts\python.exe -X utf8 verify.py
.\.venv\Scripts\python.exe -X utf8 audit.py
```

Review the reports in `evidence/`: `tests.xml`, `browser.json`, `memory.csv`, the six page screenshots and `summary.json`. Compare the original pages against the intended strings in `fixtures/gold.json`, including IDs, Arabic-Indic date order, the negation and highlight placement. Fixture generation and assertions share the reference transcription; the extractor never imports it. Font and browser versions can affect rendering. Timings and memory measurements apply to the machine that ran the check.

The test harness samples process-tree resident memory (including shared pages counted per process). It requires a 1 GiB declared ceiling plus a 1 GiB system reserve. The declared ceiling must fit within both 3 GiB and initial available memory minus 1 GiB. It aborts on a sampled breach of the declared ceiling or the live reserve. Sampling is not an OS-enforced allocation limit. Network checks cover Python socket audit events and browser page requests, not system-wide packet capture.

## Input limits

One horizontal, single-column, text-only PDF, 1–5 pages, up to 5 MiB. The physical page count includes covers. The current Arabic reconstruction handles a constrained range of visual glyph sequences with embedded numbers and identifiers. It is not a full inverse Unicode bidi algorithm. Unsupported geometry, ambiguous script patterns and rendering modes can be rejected deliberately; unreliable font mappings cannot all be detected. No guarantees for arbitrary, malicious or private inputs.

## DI-001 verification evidence

[Acceptance report](evidence/acceptance.md) | [Measurements](evidence/summary.json) | [Independent review](evidence/review-disposition.md) | [Checksums](evidence/SHA256SUMS)

The published test XML omits the workstation hostname. The manifest covers all tracked files except itself. `audit.py --check` verifies the release inventory, checks for common private paths in text files and compares file hashes without modifying evidence. Review changes and inspect screenshots before publication. For documentation or CI updates, `audit.py --manifest` refreshes hashes without regenerating benchmark results. The published measurements come from the original offline trial; CI does not repeat the browser or hardware benchmark.

![Bilingual PDF evidence viewer with a highlighted Arabic line](evidence/DEV-001-p2.png)
