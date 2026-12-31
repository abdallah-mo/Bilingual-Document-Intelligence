"""Generate only synthetic PDFs. Do not redistribute the source font file."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from fpdf import FPDF

HERE = Path(__file__).parent
FONT = Path(os.environ["WINDIR"]) / "Fonts" / "arial.ttf"


def make_pdf(pages, *, password=False, image=None, hidden=False, overlap=False,
             rotated=False, white=False, columns=False):
    pdf = FPDF(unit="pt", format=(500, 460))
    pdf.set_creation_date(datetime(2026, 1, 1, tzinfo=timezone.utc))
    pdf.add_font("Demo", fname=FONT)
    pdf.set_auto_page_break(False)
    if password:
        pdf.set_encryption(owner_password="synthetic", user_password="test")
    for number, lines in enumerate(pages):
        pdf.add_page()
        for i, line in enumerate(lines):
            rtl = "\u0600" <= line[0] <= "\u06ff"
            pdf.set_text_shaping(True, direction="rtl" if rtl else "ltr")
            pdf.set_font("Demo", size=21 if i == 0 else 16)
            pdf.set_text_color(*( (255,) if white else (24, 46, 66) ))
            pdf.set_xy(38, 36 + i * (0 if overlap else 62))
            if hidden:
                pdf.text_mode = 3
            with pdf.rotation(90 if rotated else 0, x=100, y=100):
                pdf.cell(424, 32, line, align="R" if rtl else "L")
            if columns:
                pdf.set_xy(300, 36 + i * 62)
                pdf.cell(100, 32, "Column")
        if image and number == len(pages) - 1:
            pdf.image(image, x=60, y=320, w=30)
    return bytes(pdf.output())


if __name__ == "__main__":
    for fixture, pages in json.loads((HERE / "gold.json").read_text("utf8")).items():
        (HERE / f"{fixture}.pdf").write_bytes(make_pdf(pages))
