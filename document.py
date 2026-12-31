"""Small, in-memory native-PDF pipeline. Only trusted trial documents are supported."""
import io
import re
import threading
import unicodedata
from dataclasses import dataclass
from uuid import uuid4

import pdfplumber
import pypdfium2 as pdfium
from pdfminer.pdfinterp import PDFContentParser
from pdfminer.psparser import PSEOF, PSKeyword
from PIL import ImageDraw

PDFIUM_LOCK = threading.Lock()


class DocumentError(ValueError):
    pass


@dataclass(frozen=True)
class Block:
    key: str
    page: int
    text: str
    box: tuple[float, float, float, float]
    start: int
    end: int


@dataclass(frozen=True)
class Document:
    content: bytes
    pages: int
    blocks: tuple[Block, ...]


def _validate_page(page):
    if (page.rotation or page.cropbox != page.mediabox or page.mediabox[:2] != (0, 0)
            or not (0 < page.width <= 1200 and 0 < page.height <= 1200)
            or page.page_obj.attrs.get("UserUnit", 1) != 1):
        raise DocumentError("Unsupported page geometry")
    parser = PDFContentParser(page.page_obj.contents)
    try:
        while True:
            _, obj = parser.nextobject()
            if isinstance(obj, PSKeyword) and obj.name in (
                b"Tr", b"Do", b"BI", b"gs", b"W", b"W*", b"BDC", b"sh"
            ):
                raise DocumentError("Unsupported graphics or visibility settings")
    except PSEOF:
        pass
    if page.images or page.annots or page.rects or page.curves or page.lines:
        raise DocumentError("Only plain digital text pages are supported")
    if not page.chars or len(page.chars) > 5000:
        raise DocumentError("Empty or overly dense page")
    for c in page.chars:
        color = c.get("non_stroking_color")
        if color is not None:
            channels = (color,) if isinstance(color, (float, int)) else color
            if len(channels) not in (1, 3) or min(channels) > 0.8:
                raise DocumentError("Unsupported or low-contrast text")
        if (not c["upright"] or c["matrix"][1:3] != (0, 0) or c["matrix"][0] <= 0
                or c["matrix"][3] <= 0 or c["width"] <= 0 or c["height"] <= 0
                or c["x0"] < 0 or c["top"] < 0 or c["x1"] > page.width
                or c["bottom"] > page.height):
            raise DocumentError("Invalid glyph geometry")
        if (not c["text"] or "(cid:" in c["text"] or "\ufffd" in c["text"]
                or any(unicodedata.category(v).startswith("C") for v in c["text"])):
            raise DocumentError("Untrusted character mapping")


def _rows(page):
    rows = []
    for c in sorted(page.chars, key=lambda item: item["top"]):
        if rows and abs(c["top"] - rows[-1][0]["top"]) < 2:
            rows[-1].append(c)
        elif rows and c["top"] < max(g["bottom"] for g in rows[-1]):
            raise DocumentError("Ambiguous line geometry")
        else:
            rows.append([c])
    for row in rows:
        row.sort(key=lambda c: c["x0"])
        for a, b in zip(row, row[1:]):
            gap = b["x0"] - a["x1"]
            if gap < -0.2 * min(a["width"], b["width"]) or gap > a["size"] * 0.6:
                raise DocumentError("Overlapping glyphs or multiple columns")
        text = _read_row(row)
        if not text.strip():
            raise DocumentError("Blank text line")
        yield text, (row[0]["x0"], min(c["top"] for c in row),
                     row[-1]["x1"], max(c["bottom"] for c in row))


def _read_row(row):
    # On supported Arabic lines, preserve LTR tokens such as dates and policy IDs.
    visual = "".join(c["text"] for c in row)
    if any(unicodedata.bidirectional(ch) in ("R", "NSM") for ch in visual):
        raise DocumentError("Unsupported direction or combining mark")
    if not any(unicodedata.bidirectional(ch) == "AL" for ch in visual):
        return visual
    if re.search("[a-zA-Z]", visual) and not re.fullmatch(
        r"[A-Za-z0-9]+(?:[-./][A-Za-z0-9]+)* [^a-zA-Z]+", visual
    ):
        raise DocumentError("Ambiguous mixed-direction line")
    # Keep ligatures (e.g. lam-alef) atomic. Hyphens between AN runs are
    # neutral, so date components change places, unlike a decimal separator.
    parts = []
    run = ""
    for c in row:
        token = c["text"]
        if re.fullmatch(r"[A-Za-z0-9٠-٩./٫٬,:-]+", token):
            run += token
            continue
        if run:
            parts.extend(re.findall(
                r"[٠-٩]+(?:[./٫٬,:][٠-٩]+)*|[a-zA-Z0-9]+(?:[-./,:][a-zA-Z0-9]+)*|.",
                run,
            ))
            run = ""
        parts.append(token)
    if run:
        raise DocumentError("Ambiguous right edge of Arabic line")
    return "".join(reversed(parts))


def ingest(data: bytes) -> Document:
    if not data or len(data) > 5 * 1024**2:
        raise DocumentError("Invalid file size")
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise DocumentError("Invalid PDF")
    blocks = []
    generation = uuid4().hex
    try:
        with pdfplumber.open(io.BytesIO(data), strict_metadata=True) as pdf:
            if pdf.doc.encryption or not 1 <= len(pdf.pages) <= 5:
                raise DocumentError("Encrypted PDF or invalid page count")
            for page in pdf.pages:
                _validate_page(page)
                offset = 0
                for text, box in _rows(page):
                    blocks.append(Block(f"{generation}:{len(blocks)}", page.page_number,
                                        text, box, offset, offset + len(text)))
                    offset += len(text) + 1
                page.close()
            return Document(data, len(pdf.pages), tuple(blocks))
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError("Unable to validate digital PDF") from exc


def preview(document, block, mark=True):
    if block not in document.blocks:
        raise DocumentError("Inactive evidence")
    with PDFIUM_LOCK, pdfium.PdfDocument(document.content) as pdf:
        page = pdf[block.page - 1]
        try:
            bitmap = page.render(scale=1.5)
            try:
                image = bitmap.to_pil().convert("RGB")
            finally:
                bitmap.close()
        finally:
            page.close()
    if mark:
        x, y, right, bottom = (round(v * 1.5) for v in block.box)
        ImageDraw.Draw(image, "RGBA").rectangle(
            (x - 2, y - 2, right + 2, bottom + 2),
            fill=(255, 191, 0, 65), outline=(169, 96, 0, 220), width=2)
    return image
