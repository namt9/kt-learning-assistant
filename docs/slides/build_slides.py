"""Dựng bộ slide thành một file HTML duy nhất, chạy offline.

Nguồn nằm trong docs/slides/src (mỗi slide một file, deck.json giữ thứ tự). Ảnh và font được nhúng
vào file, nên chỉ cần mang theo một file Slide_Nhom5.html.

    python docs/slides/build_slides.py
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
OUT = HERE / "Slide_Nhom5.html"

ARROW = (
    '<svg class="arrow" viewBox="0 0 48 32" aria-hidden="true">'
    '<path d="M2 16h34M28 6l12 10-12 10" fill="none" stroke="#e2622f" stroke-width="5" '
    'stroke-linecap="round" stroke-linejoin="round"/></svg>'
)

PLAYER_CSS = """
html, body { margin: 0; height: 100%; background: #0b0f18; overflow: hidden; }
#stage { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px;
  transform-origin: 0 0; }
#stage > section { position: absolute; inset: 0; box-sizing: border-box; display: none; }
#stage > section.on { display: flex; }
#stage > section aside { display: none; }
.rise { animation-play-state: paused; }
#stage > section.on .rise { animation-play-state: running; }
#hud { position: fixed; right: 16px; bottom: 12px; font: 14px/1.4 sans-serif; color: #8a93a6;
  background: rgba(11, 15, 24, .7); padding: 4px 10px; border-radius: 6px; user-select: none; }
#notes { position: fixed; left: 0; right: 0; bottom: 0; max-height: 34vh; overflow: auto;
  background: #111827f2; color: #e5e7eb; font: 20px/1.5 "Be Vietnam Pro", sans-serif;
  padding: 16px 24px 40px; display: none; border-top: 3px solid #e2622f; }
#notes.on { display: block; }
#notes .meta { font-size: 15px; color: #9ca3af; margin-bottom: 6px; }
#help { position: fixed; inset: 0; display: none; place-items: center; background: #000a; }
#help.on { display: grid; }
#help div { background: #fff; color: #111; font: 18px/1.7 sans-serif; padding: 24px 32px;
  border-radius: 12px; }
kbd { border: 1px solid #bbb; border-radius: 4px; padding: 0 6px; background: #f3f3f3; }
@media print {
  @page { size: 1920px 1080px; margin: 0; }
  html, body { height: auto; overflow: visible; background: none; }
  #stage { position: static; transform: none !important; width: 1920px; height: auto; }
  #stage > section { position: relative; display: flex !important; width: 1920px;
    height: 1080px; break-after: page; }
  .rise { animation: none !important; }
  #hud, #notes, #help { display: none !important; }
}
"""

PLAYER_JS = """
const slides = [...document.querySelectorAll('#stage > section')];
const nMain = MAIN_COUNT;
const stage = document.getElementById('stage');
const hud = document.getElementById('hud');
const notes = document.getElementById('notes');
const help = document.getElementById('help');
let cur = 0, t0 = null;
function fit() {
  const s = Math.min(innerWidth / 1920, innerHeight / 1080);
  stage.style.transform = `scale(${s}) translate(-960px, -540px)`;
}
function fmt(ms) {
  const s = Math.floor(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}
function tick() {
  const label = cur < nMain ? `${cur + 1} / ${nMain}` : `Phụ lục ${cur - nMain + 1}`;
  const time = t0 === null ? 'bấm T để bấm giờ' : fmt(Date.now() - t0) + ' / 10:00';
  hud.textContent = `${label} · ${time}`;
}
function show(i) {
  cur = Math.max(0, Math.min(slides.length - 1, i));
  slides.forEach((s, k) => s.classList.toggle('on', k === cur));
  const a = slides[cur].querySelector('aside');
  notes.innerHTML = '<div class="meta">Ghi chú người nói · slide ' + (cur + 1) + '</div>' +
    (a ? a.innerHTML : '<i>Không có ghi chú</i>');
  history.replaceState(null, '', '#' + (cur + 1));
  tick();
}
addEventListener('keydown', (e) => {
  const k = e.key;
  if (['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter'].includes(k)) show(cur + 1);
  else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(k)) show(cur - 1);
  else if (k === 'Home') show(0);
  else if (k === 'End') show(nMain - 1);
  else if (k === 'a' || k === 'A') show(nMain);
  else if (k === 'n' || k === 'N') notes.classList.toggle('on');
  else if (k === 't' || k === 'T') { t0 = t0 === null ? Date.now() : null; tick(); }
  else if (k === 'f' || k === 'F') {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen();
  } else if (k === '?' || k === 'h' || k === 'H') help.classList.toggle('on');
  else if (k === 'Escape') help.classList.remove('on');
  else return;
  e.preventDefault();
});
addEventListener('click', (e) => {
  if (e.target.closest('#notes, #help')) return;
  show(e.clientX > innerWidth / 3 ? cur + 1 : cur - 1);
});
addEventListener('resize', fit);
setInterval(tick, 1000);
fit();
show((parseInt(location.hash.slice(1), 10) || 1) - 1);
"""

HELP = (
    "<b>Phím tắt</b><br>"
    "<kbd>→</kbd> <kbd>Space</kbd> slide sau · <kbd>←</kbd> slide trước · "
    "bấm chuột phải/trái màn hình<br>"
    "<kbd>F</kbd> toàn màn hình · <kbd>N</kbd> ghi chú người nói · "
    "<kbd>T</kbd> bắt đầu/dừng bấm giờ<br>"
    "<kbd>Home</kbd> slide đầu · <kbd>End</kbd> slide kết luận · <kbd>A</kbd> vào phụ lục<br>"
    "In ra PDF: <kbd>Ctrl</kbd>+<kbd>P</kbd>, chọn Lưu dưới dạng PDF, bỏ lề · "
    "<kbd>H</kbd> đóng/mở bảng này"
)


def data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def inline_assets(html: str, base: Path, pattern: str, mime: str) -> str:
    return re.sub(pattern, lambda m: data_uri(base / m.group(0), mime), html)


def slide_html(name: str) -> str:
    html = (SRC / "slides" / f"{name}.html").read_text(encoding="utf-8")
    html = re.sub(r"<x-shape[^>]*kind=\"arrow-right\"[^>]*></x-shape>", ARROW, html)
    # Hình vẽ tay còn sót (đường kẻ, hình tròn đặt giữa slide) không thuộc nội dung.
    html = re.sub(r"<x-shape[^>]*></x-shape>\n?", "", html)
    return inline_assets(html, SRC, r"img/[\w.-]+\.png", "image/png")


def main() -> None:
    deck = json.loads((SRC / "deck.json").read_text(encoding="utf-8"))
    order = deck["order"]
    main_count = order.index(deck["sections"]["s5"]["start"])
    fonts = inline_assets(
        (SRC / "fonts/fonts.css").read_text(encoding="utf-8"),
        SRC / "fonts",
        r"[\w-]+\.woff2",
        "font/woff2",
    )
    deck_css = (SRC / "deck.css").read_text(encoding="utf-8")
    body = "\n".join(slide_html(n) for n in order)
    page = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{deck["title"]}</title>
<style>
{fonts}
{deck_css}
{PLAYER_CSS}
</style>
</head>
<body>
<div id="stage">
{body}
</div>
<div id="hud"></div>
<div id="notes"></div>
<div id="help"><div>{HELP}</div></div>
<script>
{PLAYER_JS.replace("MAIN_COUNT", str(main_count))}
</script>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    kb = OUT.stat().st_size // 1024
    print(f"Đã ghi {OUT} ({len(order)} slide, {main_count} slide chính, {kb} KB)")


if __name__ == "__main__":
    main()
