import io
import json
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest
import psutil
from PIL import Image, ImageChops

from fixtures.build import make_pdf
from limits import MIB, preflight, within_limit
from document import DocumentError, ingest, preview

FIXTURES = Path(__file__).parents[2] / "fixtures"
GOLD = json.loads((FIXTURES / "gold.json").read_text(encoding="utf8"))


@pytest.mark.parametrize("name", GOLD)
def test_at001_to_005_source_and_highlight(name):
    doc = ingest((FIXTURES / f"{name}.pdf").read_bytes())
    assert doc.pages == len(GOLD[name])
    for page, expected in enumerate(GOLD[name], start=1):
        available = [b for b in doc.blocks if b.page == page]
        assert [unicodedata.normalize("NFC", b.text) for b in available] == expected
        for line, block in enumerate(available):
            clean, marked = preview(doc, block, mark=False), preview(doc, block)
            changed = ImageChops.difference(clean, marked).getbbox()
            assert changed is not None
            # Independent fixture geometry: 500 x 460 pt, baseline rows 62 pt apart.
            center = (52 + line * 62) * clean.height / 460
            assert changed[1] < center < changed[3]
            assert changed[3] - changed[1] < 52 * clean.height / 460
            band = (0, int(center - 42), clean.width, int(center + 42))
            ink = clean.crop(band).convert("L").point(lambda v: 255 if v < 210 else 0).getbbox()
            assert ink
            assert changed[0] <= ink[0] and changed[2] >= ink[2]
            assert changed[1] <= band[1]+ink[1] and changed[3] >= band[1]+ink[3]
            assert all(abs(a - b * 1.5) < 5 for a, b in zip(changed, block.box))


def bad_files():
    valid = [["Test heading"]]
    raster = io.BytesIO()
    Image.new("RGB", (8, 8), "navy").save(raster, "PNG")
    return {
        "empty": b"",
        "corrupt": b"%PDF-1.5\nbroken\n%%EOF",
        "truncated": make_pdf(valid)[:-15],
        "too large": b"%PDF-" + bytes(5 * MIB),
        "encrypted": make_pdf(valid, password=True),
        "too many": make_pdf(valid * 6),
        "blank last page": make_pdf(valid + [[]]),
        "mixed last page": make_pdf(valid * 2, image=raster),
        "hidden": make_pdf(valid, hidden=True),
        "overlap": make_pdf([["One", "Two"]], overlap=True),
        "white text": make_pdf(valid, white=True),
        "rotated": make_pdf(valid, rotated=True),
        "two columns": make_pdf(valid, columns=True),
        "ambiguous": make_pdf([["Hello سياسة example"]]),
    }


def test_at006_007_whole_document_rejected():
    for case, data in bad_files().items():
        with pytest.raises(DocumentError) as caught:
            ingest(data)
        if case not in {"encrypted", "corrupt"}:
            assert caught.value.__cause__ is None, (case, caught.value.__cause__)
        print(case, str(caught.value))


def test_at002_unseen_source_and_generation():
    doc = ingest(make_pdf([["Custom"], ["Other"], ["ID: Q-03", "المبلغ: ١٢٣"]]))
    assert doc.blocks[-1].page == 3 and doc.blocks[-1].text == "المبلغ: ١٢٣"
    replacement = ingest(make_pdf([["New"]]))
    with pytest.raises(DocumentError):
        preview(replacement, doc.blocks[0])


def test_at008_budget():
    with pytest.raises(MemoryError):
        preflight(2048 * MIB - 1)
    with pytest.raises(MemoryError):
        preflight(8192 * MIB, 3073 * MIB)
    assert preflight(2048 * MIB) == 1024 * MIB
    assert preflight(8192 * MIB) == 3072 * MIB
    assert preflight(1792 * MIB, projected=512 * MIB) == 768 * MIB
    assert not within_limit(1, 1024 * MIB - 1, 1024 * MIB)
    assert not within_limit(1024 * MIB + 1, 2048 * MIB, 1024 * MIB)
    generous = preflight(8192 * MIB)
    assert within_limit(1024 * MIB, 2048 * MIB, generous)
    assert not within_limit(1536 * MIB, 2048 * MIB, generous)
    assert not within_limit(513 * MIB, 2048 * MIB, generous, declared=512 * MIB)


def test_at006_limits():
    data = make_pdf([["Small"]] * 5)
    full = data.replace(b"startxref", b" " * (5 * MIB - len(data)) + b"startxref")
    assert len(full) == 5 * MIB and ingest(full).pages == 5
    with pytest.raises(DocumentError, match="file size"):
        ingest(full + b"\n")


def test_at003_decimal():
    from document import _read_row
    assert _read_row([{"text": c} for c in "١٢٫٣٤ :غلبملا"]) == "المبلغ: ١٢٫٣٤"


def test_at003_time():
    from document import _read_row
    assert _read_row([{"text": c} for c in "١٢:٣٤ :تقولا"]) == "الوقت: ١٢:٣٤"
    assert ingest(make_pdf([["الوقت: ١٢:٣٤"]])).blocks[0].text == "الوقت: ١٢:٣٤"


def test_at008_stop_children(tmp_path):
    script = """
import subprocess, sys, threading
from limits import Watch
w = Watch(sys.argv[1])
child = subprocess.Popen([sys.executable, '-c', 'import sys;sys.stdin.read()'],stdin=subprocess.PIPE)
print(child.pid, flush=True)
with w:
    w.budget = 1
    threading.Event().wait(8)
"""
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path / "simulation.csv")],
                            capture_output=True, text=True, timeout=12)
    assert result.returncode == 70, (result.stdout, result.stderr)
    assert not psutil.pid_exists(int(result.stdout.splitlines()[0]))
