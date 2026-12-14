"""Dựng bản PowerPoint của bộ slide từ Slide_Nhom1.pdf (mỗi slide một ảnh tràn trang).

Lời thoại trong thẻ <aside> của từng slide được đưa vào Notes; các slide phụ lục bị ẩn khi
trình chiếu (vẫn mở được bằng cách gõ số slide rồi Enter). Ảnh giữ đúng thiết kế bản HTML,
nhưng chữ trên slide không sửa được trong PowerPoint: muốn sửa thì sửa docs/slides/src rồi dựng lại.

    python docs/slides/build_slides.py      # -> Slide_Nhom1.html
    google-chrome --headless=new --print-to-pdf=docs/slides/Slide_Nhom1.pdf \\
        file://$PWD/docs/slides/Slide_Nhom1.html
    python docs/slides/build_pptx.py        # -> Slide_Nhom1.pptx (cần python-pptx, pdftoppm)
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu, Inches

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
PDF = HERE / "Slide_Nhom1.pdf"
OUT = HERE / "Slide_Nhom1.pptx"


def notes_of(name: str) -> str:
    text = (SRC / "slides" / f"{name}.html").read_text(encoding="utf-8")
    m = re.search(r"<aside[^>]*>(.*?)</aside>", text, re.S)
    if not m:
        return ""
    body = re.sub(r"<br\s*/?>|</p>|</li>", "\n", m.group(1))
    body = html.unescape(re.sub(r"<[^>]+>", "", body))
    lines = [" ".join(ln.split()) for ln in body.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def main() -> None:
    deck = json.loads((SRC / "deck.json").read_text(encoding="utf-8"))
    order = deck["order"]
    appendix = order.index(deck["sections"]["s5"]["start"])  # phụ lục: ẩn khi trình chiếu
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [
                "pdftoppm",
                "-png",
                "-scale-to-x",
                "1920",
                "-scale-to-y",
                "1080",
                str(PDF),
                f"{tmp}/s",
            ],
            check=True,
        )
        pages = sorted(Path(tmp).glob("s-*.png"))
        if len(pages) != len(order):
            raise SystemExit(f"PDF có {len(pages)} trang nhưng deck.json có {len(order)} slide")
        for i, (name, img) in enumerate(zip(order, pages, strict=True)):
            slide = prs.slides.add_slide(blank)
            if i >= appendix:
                slide._element.set("show", "0")
            pic = slide.shapes.add_picture(str(img), 0, 0, prs.slide_width, prs.slide_height)
            pic.name = name
            slide.notes_slide.notes_text_frame.text = notes_of(name)
        prs.save(OUT)
    print(f"Đã ghi {OUT} ({len(order)} slide, {Emu(prs.slide_width).inches:.2f}in rộng)")


if __name__ == "__main__":
    main()
