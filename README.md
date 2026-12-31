# DocIntel AI · DI-001

Local inspection of **trusted synthetic** bilingual digital PDFs. This ticket covers upload, physical page numbering, text inspection and highlighting. Use only the supplied trial files or equivalent synthetic material. There is no OCR, question answering, remote model or persistent index.

## Local Windows trial

Use this folder as the working directory. The verified environment used 64-bit Python 3.12. Create a project-specific virtual environment before starting the viewer. `requirements.in` lists direct dependencies; `requirements.lock` records resolved versions. The test browser uses an installed Chrome with a fresh temporary profile. Generating the synthetic PDFs requires the Windows Arial font.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -X utf8 app.py
```

Open `http://127.0.0.1:7860`, choose a PDF under `fixtures`, and select an extracted line to display the source page. Stop with Ctrl+C. The interactive server watches its process tree; the user's separate browser is outside that tree. The acceptance harness launches and monitors its own browser.

## Verification

```powershell
.\.venv\Scripts\python.exe -X utf8 fixtures/build.py
.\.venv\Scripts\python.exe -X utf8 verify.py
.\.venv\Scripts\python.exe -X utf8 audit.py
```

These commands regenerate the fixtures and current verification evidence. Preserve a copy of the existing evidence before rerunning. Review `evidence/tests.xml`, `browser.json`, `memory.csv`, the six page screenshots and the summary. Visual review must compare originals with the independent intended strings in `fixtures/gold.json`, including IDs, Arabic-Indic date order, the negation and highlight placement. Fixture generation and assertions share the reference transcription; the extractor never imports it.

The test harness samples process-tree resident memory (including shared pages counted per process). It requires a 1 GiB declared ceiling plus a 1 GiB system reserve. The declared ceiling must fit within both 3 GiB and initial available memory minus 1 GiB. It aborts on a sampled breach of the declared ceiling or the live reserve. Sampling is not an OS-enforced allocation limit. Network checks cover Python socket audit events and browser page requests, not system-wide packet capture.

## Input limits

One horizontal, single-column, text-only PDF, 1–5 pages, up to 5 MiB. The physical page count includes covers. The current Arabic reconstruction handles a constrained range of visual glyph sequences with embedded numbers and identifiers. It is not a full inverse Unicode bidi algorithm. Unsupported geometry, ambiguous script patterns and rendering modes can be rejected deliberately; unreliable font mappings cannot all be detected. No guarantees for arbitrary, malicious or private inputs.

## DI-001 verification evidence

[Acceptance report](evidence/acceptance.md) | [Measurements](evidence/summary.json) | [Independent review](evidence/review-disposition.md) | [Checksums](evidence/SHA256SUMS)

The published test XML omits the workstation hostname. Checksums cover this public snapshot, including the updated setup instructions.

![Bilingual PDF evidence viewer with a highlighted Arabic line](evidence/DEV-001-p2.png)
