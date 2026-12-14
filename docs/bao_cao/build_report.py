"""Sinh báo cáo cuối kỳ (Word) từ số liệu trong repo. Cần python-docx và matplotlib.

    python docs/bao_cao/build_report.py      # -> docs/bao_cao/Bao_cao_Project1_Nhom1.docx

Số liệu đánh giá đọc từ các báo cáo sinh tự động (docs/eval_report*.md), nên chạy lại đánh giá
rồi chạy lại script này là báo cáo cập nhật theo. Sau khi nhóm đã sửa tay file Word thì KHÔNG chạy
lại (sẽ ghi đè); khi đó sửa thẳng trong Word.
"""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.section import WD_SECTION  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/bao_cao/Bao_cao_Project1_Nhom1.docx"
IMG = ROOT / "docs/img"
FONT = "Times New Roman"
NAMES = {"v0: công cụ thô": "v0", "Rule-based": "rule", "LLM thuần": "llm_only", "Hybrid": "hybrid"}


# ------------------------------------------------------------ số liệu từ báo cáo sinh tự động


def read_eval(path: Path) -> dict:
    """{cấu hình: {p, r, f1, exact, line, ci, t}} từ một docs/eval_report*.md."""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    out: dict[str, dict] = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or cells[0] not in NAMES:
            continue
        key = NAMES[cells[0]]
        d = out.setdefault(key, {})
        if len(cells) == 7 and re.fullmatch(r"\d\.\d\d", cells[1]):
            d.update(p=cells[1], r=cells[2], f1=cells[3], exact=cells[4], line=cells[5])
        elif len(cells) == 4 and cells[2].startswith("["):
            d["ci"] = cells[2]
            d["diff"] = cells[3]
        elif len(cells) == 6 and "s /" in cells[5]:
            d["t"] = cells[5].split("/")[0].strip()
            d["fallback"] = cells[2]
    return out


SON = read_eval(ROOT / "docs/eval_report.md")
LOPO = read_eval(ROOT / "docs/eval_report_lopo.md")
OLL = read_eval(ROOT / "docs/eval_report_ollama.md")


def num(d: dict, cfg: str, key: str, default: str = "–") -> str:
    return d.get(cfg, {}).get(key, default)


# ------------------------------------------------------------ hình kiến trúc


def draw_architecture(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 46)
    ax.axis("off")

    def box(x, y, w, h, title, sub="", color="#2a78d6", fill="#eaf2fc"):
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=fill, edgecolor=color, linewidth=1.4))
        ax.text(
            x + w / 2,
            y + h * 0.62,
            title,
            ha="center",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#1a1d24",
        )
        if sub:
            ax.text(
                x + w / 2, y + h * 0.27, sub, ha="center", va="center", fontsize=8, color="#545a66"
            )

    def arrow(x1, y1, x2, y2):
        ax.annotate(
            "", (x2, y2), (x1, y1), arrowprops={"arrowstyle": "->", "color": "#545a66", "lw": 1.2}
        )

    box(
        30,
        39,
        40,
        6,
        "Giao diện web",
        "nộp bài · chẩn đoán · lộ trình · chat · hồ sơ · KG viewer",
        "#545a66",
        "#f2f1ec",
    )
    box(20, 29, 30, 6, "Orchestrator", "luồng cố định, trace từng bước")
    box(56, 29, 24, 6, "Chat Agent", "định tuyến câu hỏi")
    arrow(42, 39, 37, 35)
    arrow(58, 39, 66, 35)
    steps = [
        ("Grading", "judge v0"),
        ("Mined rules", "khử nhiễu"),
        ("Cập nhật KG", "log → Neo4j"),
        ("Diagnosis", "luật + KG + LLM"),
        ("Learning-Path", "suy luận KG"),
    ]
    for i, (t, s) in enumerate(steps):
        x = 2 + i * 19.6
        box(x, 15, 17, 7.5, t, s, "#eb6834", "#fdeee6")
        if i:
            arrow(x - 2.6, 18.75, x, 18.75)
    arrow(35, 29, 35, 22.5)
    arrow(68, 29, 68, 22.5)
    box(
        2,
        2,
        30,
        7,
        "Neo4j KG + ontology OWL 2",
        "40 khái niệm · 23 lỗi · 37 hành động",
        "#1baf7a",
        "#e5f6ef",
    )
    box(35, 2, 28, 7, "SQLite", "log nộp bài, chẩn đoán, tương tác", "#1baf7a", "#e5f6ef")
    box(
        66,
        2,
        32,
        7,
        "Lớp trung gian LLM",
        "Claude · GPT (Azure) · Ollama local",
        "#1baf7a",
        "#e5f6ef",
    )
    for x in (17, 49, 82):
        arrow(x, 15, x, 9)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# ------------------------------------------------------------ tiện ích python-docx


def set_cell_shading(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def add_runs(par, text: str, size=None) -> None:
    """**đậm** và `mã` trong một đoạn."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            r = par.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("`"):
            r = par.add_run(part[1:-1])
            r.font.name = "Consolas"
        else:
            r = par.add_run(part)
        if size:
            r.font.size = Pt(size)


class Report:
    def __init__(self):
        self.doc = Document()
        self.fig_no = 0
        self.tab_no = 0
        self.headings: list[tuple[int, str]] = []
        sec = self.doc.sections[0]
        sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
        sec.left_margin = Cm(2.5)
        sec.right_margin = Cm(2.0)
        sec.top_margin = sec.bottom_margin = Cm(2.0)
        st = self.doc.styles
        normal = st["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(12)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        pf = normal.paragraph_format
        pf.space_after = Pt(4)
        pf.line_spacing = 1.15
        for name, size, before in (("Heading 1", 15, 14), ("Heading 2", 13, 8)):
            h = st[name]
            h.font.name = FONT
            h.font.size = Pt(size)
            h.font.bold = True
            h.font.color.rgb = RGBColor(0x16, 0x21, 0x3A)
            rfonts = h.element.rPr.rFonts
            for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                rfonts.attrib.pop(qn(attr), None)  # phông theme lấn phông đặt tay
            rfonts.set(qn("w:eastAsia"), FONT)
            h.paragraph_format.space_before = Pt(before)
            h.paragraph_format.space_after = Pt(4)
            h.paragraph_format.keep_with_next = True
        for name in ("List Bullet", "List Number"):
            st[name].font.name = FONT
            st[name].font.size = Pt(12)
            st[name].paragraph_format.space_after = Pt(2)

    # khối nội dung
    def h1(self, text):
        self.doc.add_heading(text, level=1)
        self.headings.append((1, text))

    def h2(self, text):
        self.doc.add_heading(text, level=2)
        self.headings.append((2, text))

    def p(self, text, align_justify=True, size=None):
        par = self.doc.add_paragraph()
        add_runs(par, text, size)
        if align_justify:
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        return par

    def bullets(self, items, numbered=False):
        for it in items:
            par = self.doc.add_paragraph(style="List Number" if numbered else "List Bullet")
            add_runs(par, it)
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def caption(self, text):
        par = self.doc.add_paragraph()
        r = par.add_run(text)
        r.italic = True
        r.font.size = Pt(10.5)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_after = Pt(8)

    def figure(self, path: Path, width_cm: float, caption: str):
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(str(path), width=Cm(width_cm))
        self.fig_no += 1
        self.caption(f"Hình {self.fig_no}. {caption}")

    def table(self, rows, widths_cm, caption=None, size=10.5):
        if caption:
            self.tab_no += 1
            cap = self.doc.add_paragraph()
            r = cap.add_run(f"Bảng {self.tab_no}. {caption}")
            r.italic = True
            r.font.size = Pt(10.5)
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap.paragraph_format.keep_with_next = True
            cap.paragraph_format.space_before = Pt(4)
        t = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for j, w in enumerate(widths_cm):  # gridCol: LibreOffice và Word đều đọc độ rộng ở đây
            t.columns[j].width = Cm(w)
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                cell = t.cell(i, j)
                cell.width = Cm(widths_cm[j])
                cell.text = ""
                par = cell.paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.line_spacing = 1.0
                add_runs(par, str(val), size)
                if i == 0:
                    for r in par.runs:
                        r.bold = True
                    set_cell_shading(cell, "DCE3EE")
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def page_numbers(self):
        sec = self.doc.sections[-1]
        par = sec.footer.paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = par.add_run()
        for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
            if tag:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tag)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            run._r.append(el)


# ------------------------------------------------------------ mục lục


def _fld(run, tag: str | None, instr: str | None = None) -> None:
    if tag:
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), tag)
    else:
        el = OxmlElement("w:instrText")
        el.set(qn("xml:space"), "preserve")
        el.text = instr
    run._r.append(el)


def insert_toc(rep: Report, before) -> list:
    """Chèn trang Mục lục trước đoạn `before`; trả về các run số trang để điền sau.

    Mục lục là trường TOC thật (Word: chuột phải > Update Field), kết quả dựng sẵn để
    LibreOffice/PDF hiển thị đúng mà không cần cập nhật trường.
    """
    d = rep.doc
    width = d.sections[-1].page_width - d.sections[-1].left_margin - d.sections[-1].right_margin
    pars, nums = [], []

    title = d.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(12)
    r = title.add_run("MỤC LỤC")
    r.bold, r.font.size = True, Pt(15)
    pars.append(title)

    for i, (level, text) in enumerate(rep.headings):
        par = d.add_paragraph()
        pf = par.paragraph_format
        pf.tab_stops.add_tab_stop(width, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        pf.left_indent = Cm(0.8 * (level - 1))
        pf.space_after = Pt(3 if level == 1 else 1)
        if i == 0:
            run = par.add_run()
            _fld(run, "begin")
            _fld(run, None, r' TOC \o "1-2" \h \z \u ')
            _fld(run, "separate")
        t = par.add_run(text)
        t.bold = level == 1
        par.add_run("\t")
        nums.append(par.add_run("0"))
        if i == len(rep.headings) - 1:
            _fld(par.add_run(), "end")
        pars.append(par)

    brk = d.add_paragraph()
    brk.add_run().add_break(WD_BREAK.PAGE)
    pars.append(brk)
    for par in pars:
        before.addprevious(par._p)
    return nums


def heading_pages(docx: Path, headings: list[tuple[int, str]]) -> list[int] | None:
    """Đổi docx sang PDF bằng LibreOffice rồi tìm trang chứa từng đề mục (theo thứ tự)."""
    if not (shutil.which("soffice") and shutil.which("pdftotext")):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, str(docx)],
            check=True,
            capture_output=True,
        )
        pdf = Path(tmp) / (docx.stem + ".pdf")
        text = subprocess.run(
            ["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True, text=True
        ).stdout
    pages = [{" ".join(ln.split()) for ln in pg.splitlines()} for pg in text.split("\f")]
    found, start = [], 2  # trang 1 bìa, trang 2 mục lục
    for _, h in headings:
        for k in range(start, len(pages)):
            if h in pages[k]:
                found.append(k + 1)
                start = k
                break
        else:
            return None
    return found


# ------------------------------------------------------------ nội dung


def cover(rep: Report) -> None:
    d = rep.doc

    def line(text, size, bold=False, before=0, after=4):
        par = d.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_before = Pt(before)
        par.paragraph_format.space_after = Pt(after)
        r = par.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold

    line("[TÊN TRƯỜNG]", 13, True)
    line("[TÊN KHOA]", 13, True, after=60)
    line("BÁO CÁO ĐỒ ÁN CUỐI KỲ", 16, True)
    line("Môn: Chuyên đề Công nghệ tri thức (CS2307) – 2026", 13, after=40)
    line("TRỢ LÝ HỌC TẬP THÔNG MINH CHO LẬP TRÌNH C/C++", 18, True)
    line("sử dụng Multi-Agent và Knowledge Graph", 15, True, after=8)
    line("(Project 1: mở rộng hệ hỗ trợ giải bài tập lập trình do nhóm tự xây)", 12, after=60)
    line("Nhóm 1", 13, True, after=8)
    t = rep.table(
        [["STT", "Họ tên", "MSSV"]]
        + [
            ["1", "Trịnh Tuấn Nam", "250101046"],
            ["2", "Nguyễn Dương Hải", "250101015"],
            ["3", "Cao Đức Trí", "250101069"],
            ["4", "Trần Nguyên Phong", "250101099"],
            ["5", "Nguyễn Quốc Khánh", "26848095"],
        ],
        [1.5, 7.0, 4.0],
        size=11.5,
    )
    del t
    line("Giảng viên: PGS.TS Nguyễn Đình Hiển", 13, before=30)
    line("Tháng 12/2026", 13, before=50)


def body(rep: Report) -> None:
    s, lo, ol = SON, LOPO, OLL

    rep.h1("Tóm tắt")
    rep.p(
        "Sinh viên năm nhất học C/C++ thường bị kẹt ở những thông báo lỗi đúng nhưng khó hiểu, và "
        "không biết sau khi sửa lỗi nên học lại khái niệm nào. Nhóm xây một trợ lý học tập gồm hai "
        "phiên bản trên cùng mã nguồn: **v0**, hệ hỗ trợ giải bài tập dựa trên luật do nhóm tự xây "
        "vì không có sẵn hệ cũ; và **v1**, mở rộng v0 bằng Knowledge Graph (Neo4j và ontology OWL "
        "2), luật chẩn đoán khai phá từ log bằng Apriori, suy luận lai (luật kiểm chứng lỗi, LLM "
        "giải thích) và hệ đa agent (chấm bài, chẩn đoán, lộ trình học, hội thoại, hồ sơ năng "
        f"lực). Trên benchmark 270 bài lỗi có nhãn, F1 xác định lỗi tăng từ {num(s, 'v0', 'f1')} "
        f"(v0) lên {num(s, 'hybrid', 'f1')} (Hybrid, LLM Claude Sonnet 4.6, 30 bài); luật khử "
        f"nhiễu khai phá được giữ F1 {num(lo, 'rule', 'f1')} khi thử trên bài tập chưa thấy. Lời "
        "giải thích của Hybrid được hai giám khảo LLM chấm 4.77 và 4.85 trên thang 5, so với 3.09 "
        "và 2.99 của gợi ý cố định."
    )

    rep.h1("1. Giới thiệu")
    rep.p(
        "Đề bài Project 1 yêu cầu mở rộng một hệ hỗ trợ giải bài tập lập trình có sẵn thành trợ "
        "lý học tập thông minh, dùng Knowledge Graph với chuỗi bắt buộc "
        "`StudentCode –EXHIBITS→ BugPattern –REMEDIATED_BY→ PedagogicalAction`, khai phá luật, "
        "suy luận lai, kiến trúc đa agent, và so sánh ba cách chẩn đoán: LLM thuần, Rule-based và "
        "Hybrid. Nhóm không có sẵn hệ cũ, nên tuần đầu tự xây hệ nền v0 và gắn tag git `v0` làm "
        "mốc, rồi mở rộng thành v1 trong ba tuần còn lại."
    )
    rep.p("Đóng góp chính của nhóm:")
    rep.bullets(
        [
            "**Hệ nền v0** chạy trọn luồng: sandbox Docker, chấm theo test, phát hiện lỗi bằng gcc, "
            "cppcheck, sanitizer và 10 luật tự viết, quy về 23 mã lỗi chung.",
            "**Knowledge Graph và ontology** cho C/C++: 40 khái niệm, 67 quan hệ tiên quyết, 23 "
            "mẫu lỗi, 37 hành động sư phạm, 10 bài tập; ontology OWL 2 sinh từ cùng nguồn.",
            "**Luật chẩn đoán khai phá từ log** có nhãn, được kiểm tra trên bài tập chưa thấy; chỉ "
            "luật khử nhiễu tổng quát được và được đưa vào hệ.",
            "**Suy luận lai có kiểm chứng**: luật chốt lỗi, LLM giải thích trong ràng buộc JSON "
            "schema, lỗi LLM đề xuất thêm chỉ được giữ khi qua kiểm tra.",
            "**Đánh giá định lượng** v0 / Rule-based / LLM thuần / Hybrid về độ chính xác, độ tin "
            "cậy, chất lượng giải thích (rubric, hai giám khảo LLM chấm mù) và khoảng tin cậy.",
        ]
    )

    rep.h1("2. Cơ sở lý thuyết và nghiên cứu liên quan")
    rep.p(
        "**Knowledge Graph và ontology.** Knowledge Graph biểu diễn tri thức thành các thực thể và "
        "quan hệ có kiểu [13]; ontology OWL 2 [8] bổ sung ngữ nghĩa hình thức (lớp, thuộc tính "
        "bắc cầu, thuộc tính nghịch đảo, lớp định nghĩa) để bộ suy luận tự phân loại cá thể. Trong "
        "giáo dục, đồ thị khái niệm với quan hệ tiên quyết là nền cho việc sắp lộ trình học."
    )
    rep.p(
        "**Khai phá luật kết hợp.** Apriori [6] tìm các tập mục phổ biến theo ngưỡng support rồi "
        "sinh luật X → Y có confidence và lift đủ cao. Nhóm dùng Apriori trên giao dịch là các "
        "quan sát của một bài nộp (kết quả chấm, cảnh báo công cụ, đặc trưng code) kèm nhãn lỗi."
    )
    rep.p(
        "**LLM và suy luận lai.** LLM giải thích tự nhiên nhưng có thể sinh nội dung sai, tức "
        "hallucination [11]. Hướng suy luận lai dùng thành phần ký hiệu (luật, KG) để kiểm chứng "
        "và cung cấp dữ kiện, LLM chỉ diễn đạt. Chất lượng văn bản của LLM thường được chấm bằng "
        "LLM-as-judge [9], với lưu ý giám khảo có thể ưu ái văn phong của chính nó."
    )
    rep.p(
        "**Hệ đa agent và mô hình sinh viên.** Hệ đa agent chia bài toán thành các agent có vai "
        "trò riêng phối hợp với nhau [12]. Mô hình phong cách học Felder–Silverman [7] mô tả người "
        "học theo các chiều như hình ảnh/lời và thực hành/suy ngẫm; nhóm dùng hai chiều này."
    )
    rep.p(
        "**Lỗi phổ biến của người mới học C.** Trên dữ liệu C thật ở IIT Kanpur, TRACER [1] ghi "
        "nhận các nhóm lỗi biên dịch thường gặp (thiếu định danh, dùng biến chưa khai báo, toán hạng "
        "không hợp lệ…) và khoảng một nửa sinh viên cần trợ giảng giải thích; DeepFix [2] sửa trọn 27% "
        "trong 6.971 bài lỗi biên dịch; với lỗi logic, các công cụ sửa lỗi tự động chỉ sửa được "
        "khoảng 30% trong 661 bài của ITSP [3]. Khảo sát 47 công trình [4] cho thấy lỗi vòng lặp, "
        "điều kiện và mảng là phổ biến nhất; lỗi truy cập mảng và lệch biên tốn nhiều thời gian "
        "sửa nhất [5]."
    )
    rep.table(
        [
            ["Lỗi phổ biến theo tài liệu", "Bug Pattern của hệ thống"],
            ["Thiếu `;`, expected identifier/expression, thiếu ngoặc [1]", "SYNTAX_ERROR"],
            ["Dùng biến chưa khai báo [1]", "UNDECLARED_ID"],
            ["scanf thiếu `&` (ví dụ đầu tiên của [1])", "SCANF_MISSING_AMP"],
            ["Biến chưa khởi tạo [4]", "UNINIT_VAR"],
            ["Lệch một phần tử, truy cập mảng ngoài phạm vi [4, 5]", "OFF_BY_ONE, ARRAY_OOB"],
            ["Chia nguyên khi cần chia thực [4]", "INT_DIVISION"],
            ["Vòng lặp vô hạn, `;` thừa sau if/for [4]", "INFINITE_LOOP, STRAY_SEMICOLON"],
            ["Nhầm `=` với `==` [4]", "ASSIGN_IN_COND"],
            [
                "Trả sai giá trị, hiểu sai đề, sai thuật toán [4, 5]",
                "Chưa có mã riêng (chỉ thấy qua WA)",
            ],
        ],
        [10.0, 6.0],
        "Đối chiếu lỗi phổ biến trong tài liệu với danh mục 23 Bug Pattern của hệ thống.",
    )

    rep.h1("3. Hệ nền v0")
    rep.p(
        "v0 là một luồng cố định: chọn bài → nộp code → biên dịch và chạy test → báo lỗi bằng "
        "luật → lưu log. Mỗi lệnh biên dịch hoặc chạy là một container Docker riêng, tắt mạng, "
        "giới hạn bộ nhớ, số tiến trình và CPU, không chạy bằng root. Kết quả chấm gồm "
        "AC/WA/CE/RE/TLE/MLE và điểm theo tỉ lệ test đạt."
    )
    rep.p(
        "Lỗi được gom từ bốn nguồn và quy về danh mục chung 23 Bug Pattern: cảnh báo gcc "
        "(`-Wall -Wextra`), cppcheck, AddressSanitizer/UndefinedBehaviorSanitizer/LeakSanitizer khi "
        "chạy lại với bản biên dịch có sanitizer, và các luật tự viết (6 luật lúc gắn tag `v0`, "
        "thêm 4 luật sau). Mỗi mã lỗi đi kèm một câu gợi ý cố định. Hạn chế của v0 là động lực cho "
        "v1: gợi ý giống nhau cho mọi bài, một lỗi gốc kéo theo nhiều cảnh báo trùng, không có lộ "
        "trình học và không cá nhân hoá."
    )
    rep.table(
        [
            ["Luật tự viết", "Mã lỗi", "Ví dụ bắt được"],
            ["Thiếu & trong scanf", "SCANF_MISSING_AMP", '`scanf("%d", n)` với n là int'],
            ["Phép gán trong điều kiện", "ASSIGN_IN_COND", "`if (x = 0)`"],
            ["Dấu ; thừa sau if/for/while", "STRAY_SEMICOLON", "`for (i = 0; i < n; i++);`"],
            ["Lệch biên vòng lặp duyệt mảng", "OFF_BY_ONE", "`for (i = 0; i <= n; i++) a[i] = 0;`"],
            ["Chia nguyên gán cho số thực", "INT_DIVISION", "`double tb = tong / n;` (int / int)"],
            ["Cấp phát không giải phóng", "MEM_LEAK", "có malloc nhưng không có free"],
            ["Chia cho hằng 0", "DIV_BY_ZERO", "`a / 0`, `x %= 0`"],
            [
                "Điều kiện luôn đúng hoặc luôn sai",
                "CONST_CONDITION",
                "`unsigned i; ... i >= 0`, `n == n`",
            ],
            ["Vòng lặp không có lối thoát", "INFINITE_LOOP", "`while (1)` không có break/return"],
            ["Trả địa chỉ biến cục bộ", "DANGLING_PTR", "`char kq[100]; ... return kq;`"],
        ],
        [5.4, 4.0, 6.6],
        "Mười luật tự viết (heuristic trên mã nguồn đã bỏ comment và chuỗi); 4 luật cuối thêm sau tag v0.",
        size=10,
    )

    rep.h1("4. Hệ thống v1")
    rep.h2("4.1. Kiến trúc")
    arch = IMG / "report/kien_truc.png"
    arch.parent.mkdir(parents=True, exist_ok=True)
    draw_architecture(arch)
    rep.figure(arch, 15.5, "Kiến trúc v1: Orchestrator điều phối năm bước cho mỗi lần nộp bài.")
    rep.p(
        "Orchestrator chạy năm bước cho mỗi lần nộp: chấm bài (bọc judge của v0) → khử nhiễu bằng "
        "luật khai phá → lưu log và cập nhật KG → chẩn đoán → lộ trình học. Vì luồng cố định, "
        "Orchestrator viết bằng Python thuần thay cho LangGraph. Mỗi bước ghi trace (trạng thái, "
        "thời gian) và có đường dự phòng: Neo4j không chạy thì dùng tri thức đọc từ YAML, LLM lỗi "
        "thì giải thích bằng luật, nên sinh viên luôn nhận được ít nhất kết quả chấm. Các khối "
        "trao đổi qua schema pydantic chung."
    )

    rep.h2("4.2. Knowledge Graph và ontology")
    rep.p(
        "Tri thức viết trong các file YAML, được kiểm tra tính nhất quán (không tham chiếu treo, "
        "quan hệ tiên quyết không có chu trình, mỗi mẫu lỗi có ít nhất một hành động sư phạm) rồi "
        "nạp vào Neo4j. Mỗi lần nộp bài được ghi vào KG thành `StudentCode` nối tới các "
        "`BugPattern` nó thể hiện (kèm dòng, nguồn, độ tin cậy)."
    )
    rep.table(
        [
            ["Nút", "Số lượng", "Quan hệ chính"],
            ["ConceptGroup", "5", "Concept –PART_OF→ ConceptGroup"],
            ["Concept (level 1–3)", "40", "Concept –PREREQUISITE_OF→ Concept (67 cạnh)"],
            ["BugPattern", "23", "BugPattern –RELATED_TO→ Concept"],
            [
                "PedagogicalAction (6 loại)",
                "37",
                "BugPattern –REMEDIATED_BY→ PedagogicalAction –TEACHES→ Concept",
            ],
            ["Problem", "10", "Problem –PRACTICES→ Concept"],
            [
                "Student, StudentCode",
                "từ log",
                "Student –SUBMITTED→ StudentCode –EXHIBITS→ BugPattern",
            ],
        ],
        [4.4, 2.0, 9.6],
        "Thành phần của Knowledge Graph.",
    )
    rep.p(
        "Ontology OWL 2 sinh từ cùng nguồn YAML nên luôn khớp với đồ thị. `prerequisiteOf` khai báo "
        "bắc cầu, các quan hệ có nghịch đảo, và các lớp định nghĩa (`MemoryBug`, `PointerBug`, "
        "`RemediableBug`, `BeginnerConcept`, lớp hành động theo phong cách học) để reasoner tự phân "
        "loại. Kiểm tra bằng OWL RL không có mâu thuẫn và suy ra 23/23 mẫu lỗi đều có cách khắc "
        "phục. Luật khai phá cũng được biểu diễn thành cá thể trong ontology."
    )
    rep.figure(
        IMG / "ui/kg.png",
        13.5,
        "KG viewer: mẫu lỗi OFF_BY_ONE nối tới các khái niệm liên quan và bốn hành động khắc phục.",
    )

    rep.h2("4.3. Khai phá luật chẩn đoán")
    rep.p(
        "Không có log thật, nhóm sinh log có nhãn bằng cách cài lỗi có chủ đích vào lời giải mẫu "
        "của 10 bài tập (19 toán tử như bỏ `&` trong scanf, đổi `<` thành `<=`, bỏ khởi tạo, free "
        "sớm), được 270 bài, rồi chấm bằng v0. Mỗi bài thành một giao dịch gồm mục quan sát được "
        "(`verdict`, `found` là lỗi công cụ báo, `feat` là đặc trưng code, `concept`) và nhãn "
        "(`bug` là lỗi thật, `fp` là cảnh báo không phải lỗi thật). Apriori chạy với "
        "min_support 0.03, min_confidence 0.7, tập mục tối đa 4, vế trái chỉ gồm mục quan sát "
        "được, cho hai loại luật:"
    )
    rep.bullets(
        [
            "**Luật bổ sung** `{…} → bug=X` (39 luật): đoán lỗi công cụ bỏ sót.",
            "**Luật khử nhiễu** `{found=A, …} → fp=A` (29 luật): A chỉ là hệ quả của lỗi gốc khác, "
            "ví dụ thiếu `&` trong scanf khiến chương trình đọc biến chưa khởi tạo rồi crash, nên "
            "công cụ báo thêm lỗi biến chưa khởi tạo.",
        ]
    )
    rep.p(
        "Đánh giá leave-one-problem-out (khai phá trên 9 bài tập, thử trên bài tập còn lại): luật "
        "khử nhiễu tăng F1 trung bình từ 0.70 lên 0.84, còn luật bổ sung làm giảm còn 0.67 vì dễ "
        "học thuộc đặc điểm từng bài. Vì vậy v1 chỉ áp luật khử nhiễu có confidence ≥ 0.8 (24 "
        "luật). Cảnh báo bị khử không bị xoá mà được gắn luật đã khử nó để truy vết."
    )
    rep.p(
        "Phân bố 461 nhãn lỗi của benchmark do số chỗ toán tử cài được quyết định: SCANF_MISSING_AMP "
        "104, INFINITE_LOOP 90, OFF_BY_ONE 83, UNINIT_VAR 27, FORMAT_MISMATCH 26, STRAY_SEMICOLON 22, "
        "các loại còn lại 3–15. Kết quả chấm của 270 bài: RE 135, TLE 59, WA 53, AC 12, CE 11. Phân "
        "bố này phản ánh thiết kế bộ cài lỗi, không phải lỗi phổ biến thật của sinh viên (Bảng 1)."
    )
    rep.table(
        [
            ["Luật khử nhiễu", "Confidence", "Diễn giải"],
            [
                "{found=NULL_DEREF, found=UNINIT_VAR} → bỏ NULL_DEREF",
                "1.00",
                "Biến chưa khởi tạo (thường do thiếu & trong scanf) làm chương trình crash; cảnh báo con trỏ NULL chỉ là hệ quả",
            ],
            [
                "{found=ARRAY_OOB, found=UNINIT_VAR} → bỏ ARRAY_OOB",
                "1.00",
                "Chỉ số mảng lấy từ biến chưa khởi tạo nên ASan báo truy cập ngoài mảng",
            ],
            [
                "{found=MISSING_BRACES, found=STRAY_SEMICOLON} → bỏ MISSING_BRACES",
                "1.00",
                "Dấu ; thừa sau for làm thân vòng lặp tách ra; cảnh báo thiếu ngoặc là hệ quả",
            ],
            [
                "{found=MEM_LEAK, found=NULL_DEREF} → bỏ NULL_DEREF",
                "1.00",
                "Chương trình dừng giữa chừng nên công cụ báo cả rò bộ nhớ lẫn NULL",
            ],
        ],
        [6.6, 2.1, 7.3],
        "Ví dụ luật khử nhiễu khai phá được (support 0.04–0.21).",
        size=10,
    )
    rep.figure(
        IMG / "eval/mining_lopo.png",
        11.5,
        "F1 trung bình trên bài tập chưa thấy khi khai phá (leave-one-problem-out, 10 bài tập).",
    )

    rep.h2("4.4. Diagnosis Agent và suy luận lai")
    rep.table(
        [
            ["Chế độ", "Xác định lỗi", "Giải thích"],
            ["Rule-based", "Luật (v0 + khử nhiễu)", "Gợi ý cố định và tri thức KG"],
            ["LLM thuần", "LLM, chỉ thấy đề, code, kết quả chấm", "LLM"],
            ["Hybrid", "Luật, cộng lỗi LLM đề xuất đã qua kiểm tra", "LLM, dựa trên dữ kiện từ KG"],
        ],
        [3.0, 7.0, 6.0],
        "Ba chế độ chẩn đoán, cũng là ba cấu hình được so sánh.",
    )
    rep.p("Chế độ Hybrid gồm các bước:")
    rep.bullets(
        [
            "**Lỗi đã kiểm chứng:** lỗi công cụ tìm thấy sau khi khử nhiễu.",
            "**Truy xuất KG:** tên lỗi, gợi ý chuẩn, khái niệm liên quan và hành động sư phạm hợp "
            "phong cách học được đưa vào prompt.",
            "**LLM có ràng buộc:** JSON schema giới hạn trường mã lỗi trong đúng danh sách đã kiểm "
            "chứng (enum), nên LLM không thể bịa mã lỗi; prompt yêu cầu chỉ gợi ý hướng sửa, không "
            "viết hộ lời giải.",
            "**LLM đề xuất thêm khi bài chưa đạt test:** lỗi công cụ bỏ sót (như lệch biên) được ghi "
            "vào trường riêng và chỉ được giữ khi mã có trong KG, chỉ đúng một dòng có thật, và "
            "không phải mã luật khử nhiễu vừa xác định là hệ quả. Lỗi được giữ mang nguồn `llm`, "
            "độ tin cậy 0.5 và nhãn “công cụ chưa kiểm chứng” trên giao diện; lỗi bị loại được ghi "
            "lại.",
            "**Dự phòng:** LLM lỗi hoặc không có khoá thì trả kết quả Rule-based kèm lý do. Kết quả "
            "lưu theo bài nộp nên xem lại không tốn phí LLM.",
        ]
    )
    rep.p(
        "Agent gọi LLM qua một lớp trung gian thống nhất; thứ tự provider cấu hình được (Claude "
        "qua API hoặc Microsoft Foundry, GPT trên Azure, Ollama chạy local), provider đầu lỗi thì "
        "thử provider sau."
    )
    rep.p(
        "**Ví dụ.** Bài P001 (tổng các phần tử của mảng) với vòng lặp `for (int i = 0; i <= n; i++)` "
        "và biến `sum` chưa khởi tạo. Bảng dưới so lời giải thích cho lỗi lệch biên của hai phiên bản:"
    )
    rep.table(
        [
            [
                "v0: gợi ý cố định theo mã lỗi",
                "v1 Hybrid: giải thích theo code (Claude Sonnet 4.6)",
            ],
            [
                "Mảng n phần tử có chỉ số từ 0 đến n-1. Vòng lặp bắt đầu từ 0 thì điều kiện thường là "
                "i < n, không phải i <= n.",
                "Dòng 6, điều kiện vòng lặp là `i <= n`, khiến vòng lặp chạy từ i=0 đến i=n, tức là n+1 "
                "lần. Mảng n phần tử chỉ có chỉ số hợp lệ từ 0 đến n-1, nên khi i=n sẽ truy cập ngoài "
                "phạm vi mảng và đọc thêm một giá trị rác vào tổng. Hướng sửa: đổi điều kiện thành "
                "`i < n`. Khái niệm: Vòng lặp, Mảng một chiều, Chỉ số và biên của mảng.",
            ],
        ],
        [6.5, 9.5],
        "Cùng một lỗi OFF_BY_ONE: gợi ý của v0 và giải thích của v1.",
        size=10.5,
    )

    rep.h2("4.5. Learning-Path Agent, Chat Agent và mô hình sinh viên")
    rep.p(
        "**Learning-Path Agent** suy luận trên KG bằng truy vấn Cypher: lấy khái niệm gắn với lỗi "
        "hiện tại, thêm khái niệm tiên quyết (mọi cấp) mà sinh viên từng mắc lỗi liên quan, sắp "
        "theo độ sâu tiên quyết (nền trước), rồi chọn cho mỗi khái niệm một hành động sư phạm chưa "
        "dùng theo thứ tự ưu tiên: sửa lỗi hiện tại, sửa lỗi từng mắc, khớp phong cách học, dễ hơn."
    )
    rep.p(
        "**Chat Agent** định tuyến câu hỏi tiếng Việt (có hoặc không dấu) bằng luật từ khoá và "
        "nhận diện tên khái niệm hoặc mã lỗi, tới sáu ý định: giải thích lỗi bài vừa nộp, nên học "
        "gì tiếp, hỏi khái niệm (KG cung cấp dữ kiện, LLM diễn đạt), hỏi năng lực, gợi ý hướng làm "
        "bài, trợ giúp. Định tuyến không cần LLM."
    )
    rep.p(
        "**Mức thành thạo** theo khái niệm tính từ log: bài AC là thành công cho các khái niệm bài "
        "tập luyện, mỗi lỗi gốc là thất bại cho các khái niệm gắn với lỗi, lần nộp thứ k (tính từ "
        "lần gần nhất) có trọng số 0.85^k, và mastery = (thành công + 1) / (thành công + thất bại "
        "+ 2). **Phong cách học** kết hợp bảng hỏi 6 câu với hành vi (mở loại hành động sư phạm "
        "nào, mở KG viewer, nộp lại ngay hay xem chẩn đoán trước); hành vi được nặng tối đa gấp "
        "đôi bảng hỏi. Phong cách hiệu lực dùng để chọn hành động trong lộ trình và đưa vào prompt."
    )

    rep.h2("4.6. Giao diện và triển khai")
    rep.figure(
        IMG / "ui/v1_result.png",
        9.0,
        "Giao diện v1, tab Kết quả: trace năm bước, giải thích từng lỗi theo dòng code, khái "
        "niệm liên quan (liên kết tới KG viewer) và lộ trình gợi ý.",
    )
    rep.p(
        "Giao diện v1 giữ bố cục của v0 (danh sách bài, ô code) và thêm ba tab: Kết quả, Hỏi trợ "
        "lý, Hồ sơ năng lực; trang KG viewer (Cytoscape.js) mở được thẳng một nút từ các liên kết. "
        "Toàn hệ thống đóng gói bằng Docker Compose (backend, Neo4j, image sandbox); backend gọi "
        "Docker của máy chủ để chạy từng bài nộp trong sandbox."
    )

    rep.h2("4.7. Kiểm thử và quy trình làm việc")
    rep.p(
        "Bộ kiểm thử tự động gồm 173 test (pytest): chấm bài trên sandbox thật, ánh xạ cảnh báo công "
        "cụ, từng luật tự viết (cả trường hợp phải báo và không được báo), tính nhất quán của tri "
        "thức, ontology sinh ra khớp file trong repo, các agent với LLM giả, script đánh giá và chấm "
        "rubric. Test Neo4j chạy trên một instance riêng vì xoá dữ liệu. CI trên GitHub Actions chạy "
        "ruff (kiểm tra và định dạng), kiểm tra tri thức, pytest và xác nhận lời giải mẫu của 10 bài "
        "tập qua hết test. Mỗi phần được phát triển trên nhánh riêng và merge qua pull request."
    )
    rep.table(
        [
            ["Tuần", "Mốc chính", "Thay đổi so với kế hoạch"],
            [
                "1 (10–16/11)",
                "Hệ nền v0 (11/11); lược đồ KG, nạp Neo4j, KG viewer (15/11)",
                "–",
            ],
            [
                "2 (17–23/11)",
                "Diagnosis Agent, khai phá luật, Orchestrator, giao diện v1, chat, phong cách học (17–18/11); ontology OWL, benchmark 270 bài, rubric (20/11); đánh giá với Claude, Hybrid có LLM đề xuất (21/11); Docker Compose (22/11)",
                "Thuyết trình dời lên 2/12 (20/11): cắt dataset ngoài, RAG tài liệu, học liên tục",
            ],
            [
                "3 (24–30/11)",
                "Slide, hướng dẫn demo (25/11); đánh giá luật leave-one-problem-out trên 270 bài, khoảng tin cậy, phiếu chấm nhiều người (26/11); Ollama trên cùng 30 bài",
                "Thuyết trình dời sang 9/12; khoá LLM cloud hết hạn (26/11), bỏ phần đánh giá cần khoá",
            ],
            [
                "4 (1–9/12)",
                "Báo cáo, chấm tay, tập thuyết trình (7–8/12), thuyết trình (9/12)",
                "–",
            ],
        ],
        [2.6, 6.9, 6.5],
        "Tiến độ bốn tuần.",
        size=10,
    )

    rep.h1("5. Thực nghiệm và đánh giá")
    rep.h2("5.1. Thiết lập")
    rep.p(
        "Benchmark gồm 270 bài lỗi có nhãn (mục 4.3), mỗi bài 1–2 lỗi, biết chính xác mã lỗi và "
        "dòng bị cài. Phần có LLM chạy trên 30 bài lấy mẫu đều theo bài tập (seed 0) do chi phí; "
        "LLM chính là Claude Sonnet 4.6. Bốn cấu hình: v0 (cảnh báo thô của công cụ), Rule-based, "
        "LLM thuần, Hybrid. Độ đo: precision, recall, F1 tính gộp trên các mã lỗi có nhãn; tỉ lệ "
        "chỉ đúng dòng lỗi (lệch tối đa 1 dòng); khoảng tin cậy 95% bằng bootstrap 2000 lần theo "
        "bài nộp, lấy mẫu cặp [10]. Chất lượng giải thích chấm theo rubric năm tiêu chí thang 1–5 "
        "(Đúng, Cụ thể, Dễ hiểu, Hướng dẫn mà không đưa lời giải, Không bịa) bởi hai giám khảo LLM "
        "khác hãng, chấm mù."
    )

    rep.h2("5.2. Kết quả xác định lỗi")
    rows = [["Cấu hình", "P", "R", "F1", "Khoảng tin cậy F1", "Dòng đúng", "Thời gian"]]
    for cfg, name in (
        ("v0", "v0: công cụ thô"),
        ("rule", "Rule-based"),
        ("llm_only", "LLM thuần"),
        ("hybrid", "Hybrid"),
    ):
        rows.append(
            [
                name,
                num(s, cfg, "p"),
                num(s, cfg, "r"),
                num(s, cfg, "f1"),
                num(s, cfg, "ci"),
                num(s, cfg, "line"),
                num(s, cfg, "t", "< 0.1s") if cfg in ("llm_only", "hybrid") else "< 0.1s",
            ]
        )
    rep.table(
        rows, [3.3, 1.3, 1.3, 1.3, 3.2, 2.2, 2.2], "Xác định lỗi trên 30 bài, Claude Sonnet 4.6."
    )
    rep.figure(IMG / "eval/detection_sonnet.png", 13.0, "Precision, recall và F1 của bốn cấu hình.")
    rep.bullets(
        [
            f"**v0 → Rule-based:** precision tăng từ {num(s, 'v0', 'p')} lên "
            f"{num(s, 'rule', 'p')}; phần lớn cảnh báo thừa của v0 là hệ quả của một lỗi gốc và bị "
            "luật khử nhiễu loại đúng.",
            f"**Rule-based → Hybrid:** recall tăng từ {num(s, 'rule', 'r')} lên "
            f"{num(s, 'hybrid', 'r')} nhờ LLM đề xuất thêm; rõ nhất ở lỗi lệch biên (OFF_BY_ONE) "
            "từ 44% lên 100%. Precision giảm còn "
            f"{num(s, 'hybrid', 'p')} do LLM đề xuất sai 3 lỗi trên 30 bài.",
            "**Ý nghĩa thống kê:** hiệu F1 của Hybrid so với Rule-based "
            f"{num(s, 'rule', 'diff')} và so với v0 {num(s, 'v0', 'diff')}; so với LLM thuần "
            f"{num(s, 'llm_only', 'diff')}.",
            f"LLM thuần chỉ đúng dòng tốt hơn ({num(s, 'llm_only', 'line')} so với "
            f"{num(s, 'hybrid', 'line')}), vì Hybrid giữ dòng do công cụ báo, thường là dòng lỗi "
            "biểu hiện chứ không phải dòng gây lỗi.",
        ]
    )
    rep.table(
        [
            ["Lỗi (số bài trong 30)", "v0", "Rule-based", "LLM thuần", "Hybrid"],
            ["OFF_BY_ONE (9)", "44%", "44%", "100%", "100%"],
            ["INFINITE_LOOP (10)", "70%", "70%", "90%", "100%"],
            ["FORMAT_MISMATCH (3)", "67%", "67%", "67%", "100%"],
            ["NULL_DEREF (2)", "100%", "50%", "100%", "50%"],
            ["10 loại lỗi còn lại (17 lượt)", "100%", "100%", "100%", "100%"],
        ],
        [5.6, 2.2, 2.6, 2.6, 2.6],
        "Recall theo loại lỗi: các loại có khác biệt giữa các cấu hình.",
    )

    rep.h2("5.3. Luật khai phá trên bài tập chưa thấy")
    rep.p(
        "Số đo ở mục 5.2 dùng luật học trên cả 270 bài, gồm cả 30 bài đánh giá, nên hơi lạc quan "
        "cho Rule-based và Hybrid. Nhóm chạy lại toàn bộ 270 bài với luật cho mỗi bài tập chỉ học "
        "từ 9 bài tập còn lại:"
    )
    rep.table(
        [
            ["Cấu hình (270 bài)", "P", "R", "F1", "Khoảng tin cậy 95%"],
            [
                "v0: công cụ thô",
                num(lo, "v0", "p"),
                num(lo, "v0", "r"),
                num(lo, "v0", "f1"),
                num(lo, "v0", "ci"),
            ],
            [
                "Rule-based (luật leave-one-problem-out)",
                num(lo, "rule", "p"),
                num(lo, "rule", "r"),
                num(lo, "rule", "f1"),
                num(lo, "rule", "ci"),
            ],
        ],
        [6.4, 1.6, 1.6, 1.6, 3.8],
        "Phần luật đo trên toàn bộ benchmark, luật không thấy bài tập đang kiểm tra.",
    )
    rep.p(
        f"F1 trung thực của Rule-based là {num(lo, 'rule', 'f1')}, thấp hơn "
        f"{num(s, 'rule', 'f1')} ở mục 5.2 nhưng vẫn hơn v0 rõ rệt (hai khoảng tin cậy không chồng "
        "nhau). Phần Hybrid và LLM thuần chưa chạy lại trên 270 bài vì khoá LLM trên cloud của "
        "nhóm hết hạn trong tuần cuối."
    )

    rep.h2("5.4. Chất lượng lời giải thích")
    rep.table(
        [
            [
                "Cấu hình",
                "Đúng",
                "Cụ thể",
                "Dễ hiểu",
                "Hướng dẫn",
                "Không bịa",
                "TB (Sonnet)",
                "TB (GPT-5.5)",
            ],
            ["Rule-based", "3.10", "1.97", "3.77", "2.67", "3.47", "3.09", "2.99"],
            ["LLM thuần", "4.87", "4.97", "4.93", "4.93", "4.60", "4.79", "4.86"],
            ["Hybrid", "4.90", "5.00", "4.90", "4.90", "4.53", "4.77", "4.85"],
        ],
        [2.6, 1.5, 1.6, 1.7, 1.9, 1.9, 2.3, 2.5],
        "Rubric thang 1–5 (năm tiêu chí theo giám khảo GPT-5.5; hai cột cuối là trung bình theo "
        "từng giám khảo).",
    )
    rep.p(
        "Cả hai giám khảo đều chấm Hybrid hơn Rule-based ở 29/30 bài; khoảng cách lớn nhất ở tiêu "
        "chí Cụ thể, vì gợi ý cố định không gắn với code của sinh viên. Hybrid và LLM thuần ngang "
        "nhau (so từng bài: 13 hơn, 10 hoà, 7 kém với giám khảo Sonnet; 5 hơn, 17 hoà, 8 kém với "
        "giám khảo GPT-5.5). Độ khớp giữa hai giám khảo trên 330 lời giải thích cao ở tiêu chí Cụ "
        "thể (Pearson 0.92) nhưng thấp ở Đúng (0.64) và Không bịa (0.47), nên nhóm chuẩn bị phiếu "
        "chấm mù 36 lời giải thích cho người chấm. [Bổ sung kết quả người chấm nếu có.]"
    )
    rep.figure(IMG / "eval/rubric_avg.png", 11.5, "Điểm rubric trung bình theo từng giám khảo.")

    rep.h2("5.5. Ảnh hưởng của LLM")
    if ol.get("hybrid", {}).get("f1"):
        rep.table(
            [
                [
                    "Cấu hình (30 bài)",
                    "F1 với Sonnet 4.6",
                    "F1 với qwen2.5 7B",
                    "Thời gian trung vị (qwen2.5 7B)",
                ],
                ["Rule-based", num(s, "rule", "f1"), num(ol, "rule", "f1"), "< 0.1s"],
                [
                    "LLM thuần",
                    num(s, "llm_only", "f1"),
                    num(ol, "llm_only", "f1"),
                    num(ol, "llm_only", "t"),
                ],
                ["Hybrid", num(s, "hybrid", "f1"), num(ol, "hybrid", "f1"), num(ol, "hybrid", "t")],
            ],
            [4.0, 3.4, 3.4, 5.2],
            "Cùng 30 bài, đổi LLM mạnh trên cloud sang LLM nhỏ chạy local trên CPU.",
        )
        rep.figure(IMG / "eval/f1_by_llm.png", 11.5, "F1 xác định lỗi của bốn cấu hình theo LLM.")
        rep.p(
            "Với LLM nhỏ, LLM thuần giảm mạnh còn F1 "
            f"{num(ol, 'llm_only', 'f1')}, trong khi Hybrid giữ "
            f"{num(ol, 'hybrid', 'f1')} nhờ phần luật kiểm chứng: khoảng tin cậy 95% của hiệu "
            f"Hybrid − LLM thuần là {num(ol, 'llm_only', 'diff')}, còn hiệu Hybrid − Rule-based là "
            f"{num(ol, 'rule', 'diff')}, tức LLM yếu không kéo Hybrid xuống dưới mức của luật. "
            "Với LLM mạnh, LLM thuần tự xác định lỗi tốt và phần luật chủ yếu đóng vai trò kiểm "
            "chứng, truy vết và dự phòng. LLM local chậm (khoảng 2 phút mỗi bài trên CPU) nên chỉ "
            "hợp làm phương án dự phòng khi không có mạng."
        )
    else:
        rep.p(
            "Bản sơ bộ với Ollama qwen2.5 7B (30 bài trên 3 bài tập, phiên bản Hybrid đầu): LLM "
            "thuần chỉ đạt F1 0.41, mỗi bài khoảng 2,5 phút trên CPU, còn Hybrid giữ 0.88 nhờ phần "
            "luật. [Cập nhật khi có kết quả trên cùng 30 bài.]"
        )

    rep.h1("6. Khác biệt giữa v0 và v1")
    rep.table(
        [
            ["Khía cạnh", "v0 (hệ nền)", "v1 (Multi-Agent + KG)"],
            ["Kiến trúc", "Một luồng cố định", "Orchestrator 5 bước, trace và dự phòng từng bước"],
            [
                "Phát hiện lỗi",
                "Công cụ + 10 luật tự viết",
                "Thêm luật khử nhiễu khai phá, lỗi LLM đề xuất có kiểm tra",
            ],
            [
                "Tri thức",
                "23 câu gợi ý cố định",
                "KG + ontology: 40 khái niệm, 23 lỗi, 37 hành động",
            ],
            ["Giải thích", "Giống nhau cho mọi bài", "Theo đúng code của sinh viên, dữ kiện từ KG"],
            ["Sau khi sửa lỗi", "Không có", "Lộ trình học suy luận trên KG"],
            ["Cá nhân hoá", "Không có", "Hồ sơ năng lực, phong cách học, hội thoại"],
            ["F1 xác định lỗi (30 bài)", num(s, "v0", "f1"), f"{num(s, 'hybrid', 'f1')} (Hybrid)"],
            ["Rubric giải thích", "3.09 / 2.99 (*)", "4.77 / 4.85 (Hybrid)"],
        ],
        [3.6, 4.6, 7.8],
        "So sánh v0 và v1. (*) Điểm của Rule-based, dùng chung câu gợi ý cố định với v0.",
    )

    rep.h1("7. Hạn chế và hướng phát triển")
    rep.bullets(
        [
            "**Chưa có bài làm thật:** lỗi được cài vào lời giải mẫu ngắn, nên phân bố lỗi do bộ "
            "cài lỗi quyết định; benchmark thiếu lỗi sai kiểu, chia cho 0, thiếu return và có rất "
            "ít lỗi cú pháp, trong khi tài liệu [1, 2] cho thấy lỗi biên dịch chiếm phần lớn giai "
            "đoạn đầu.",
            "**Mẫu so sánh có LLM nhỏ (30 bài):** chênh lệch giữa Hybrid và LLM thuần nằm trong sai "
            "số; số đo của Hybrid vẫn dùng luật học trên cả tập đánh giá.",
            "**Giám khảo LLM** đồng thuận thấp ở tiêu chí Không bịa; cần thêm người chấm.",
            "**Hướng phát triển:** thu log thật của một lớp để khai phá lại luật; thêm mã lỗi cho "
            "lỗi logic phụ thuộc đề (trả sai giá trị, sai thuật toán); học liên tục (cập nhật "
            "trọng số luật và mức thành thạo từ log mới); RAG trên giáo trình.",
        ]
    )

    rep.h1("8. Kết luận")
    rep.p(
        "Nhóm đã tự xây hệ nền v0 và mở rộng thành trợ lý học tập v1 đáp ứng các yêu cầu của đề: "
        "Knowledge Graph với chuỗi StudentCode → BugPattern → PedagogicalAction, luật chẩn đoán "
        "khai phá từ log, suy luận lai và kiến trúc đa agent. Kết quả cho thấy mỗi thành phần đóng "
        "góp một phần khác nhau: luật khử nhiễu nâng precision và tổng quát được sang bài tập mới; "
        "LLM nâng recall và làm lời giải thích cụ thể hơn hẳn; KG cung cấp tri thức để giải thích "
        "và sắp lộ trình học. Với LLM mạnh, Hybrid ngang LLM thuần về số đo nhưng mỗi lỗi có nguồn "
        "gốc rõ ràng và hệ vẫn chạy được khi LLM yếu hoặc không có."
    )

    rep.h1("Phân công công việc")
    rep.table(
        [
            ["Thành viên", "Phụ trách chính", "Mức đóng góp"],
            [
                "Trịnh Tuấn Nam",
                "Ontology, concept map, nạp KG, quản lý tiến độ, ghép báo cáo",
                "[%]",
            ],
            [
                "[Họ tên]",
                "Hệ nền v0 (sandbox, chấm bài, API, log), rule engine, Docker Compose",
                "[%]",
            ],
            ["[Họ tên]", "Bài tập và test, sinh log có nhãn, khai phá luật, benchmark", "[%]"],
            [
                "[Họ tên]",
                "Lớp LLM, Diagnosis Agent, Orchestrator, Learning-Path, Chat Agent, đánh giá",
                "[%]",
            ],
            ["[Họ tên]", "Giao diện v0/v1, KG viewer, hồ sơ năng lực, phong cách học", "[%]"],
        ],
        [4.0, 9.6, 2.4],
    )

    rep.h1("Tài liệu tham khảo")
    refs = [
        "U. Z. Ahmed, P. Kumar, A. Karkare, P. Kar, S. Gulwani. Compilation Error Repair: For the "
        "Student Programs, From the Student Programs. ICSE-SEET 2018, pp. 78–87.",
        "R. Gupta, S. Pal, A. Kanade, S. Shevade. DeepFix: Fixing Common C Language Errors by Deep "
        "Learning. AAAI 2017, pp. 1345–1351.",
        "J. Yi, U. Z. Ahmed, A. Karkare, S. H. Tan, A. Roychoudhury. A Feasibility Study of Using "
        "Automated Program Repair for Introductory Programming Assignments. ESEC/FSE 2017, "
        "pp. 740–751.",
        "N. Alzahrani, F. Vahid. Common Logic Errors for Programming Learners: A Three-decade "
        "Literature Survey. ASEE Annual Conference, 2021.",
        "A. Ettles, A. Luxton-Reilly, P. Denny. Common Logic Errors Made by Novice Programmers. "
        "ACE 2018, pp. 83–89.",
        "R. Agrawal, R. Srikant. Fast Algorithms for Mining Association Rules. VLDB 1994, "
        "pp. 487–499.",
        "R. M. Felder, L. K. Silverman. Learning and Teaching Styles in Engineering Education. "
        "Engineering Education 78(7), 1988, pp. 674–681.",
        "W3C OWL Working Group. OWL 2 Web Ontology Language Document Overview (Second Edition). "
        "W3C Recommendation, 2012.",
        "L. Zheng et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS 2023 "
        "Datasets and Benchmarks.",
        "B. Efron, R. J. Tibshirani. An Introduction to the Bootstrap. Chapman & Hall, 1993.",
        "Z. Ji et al. Survey of Hallucination in Natural Language Generation. ACM Computing Surveys "
        "55(12), 2023.",
        "M. Wooldridge. An Introduction to MultiAgent Systems, 2nd ed. Wiley, 2009.",
        "A. Hogan et al. Knowledge Graphs. ACM Computing Surveys 54(4), 2021.",
    ]
    for i, ref in enumerate(refs, 1):
        par = rep.doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.9)
        par.paragraph_format.first_line_indent = Cm(-0.9)
        par.paragraph_format.space_after = Pt(2)
        r = par.add_run(f"[{i}]\t{ref}")
        r.font.size = Pt(11)


def main() -> None:
    rep = Report()
    cover(rep)
    sec = rep.doc.add_section(WD_SECTION.NEW_PAGE)
    sec.footer.is_linked_to_previous = False  # trang bìa không đánh số
    first = len(rep.doc.element.body) - 1  # phần tử cuối là sectPr, nội dung chèn trước nó
    body(rep)
    nums = insert_toc(rep, rep.doc.element.body[first])
    rep.page_numbers()
    rep.doc.save(OUT)
    pages = heading_pages(OUT, rep.headings)
    if pages:
        for run, pg in zip(nums, pages, strict=True):
            run.text = str(pg)
        rep.doc.save(OUT)
    else:
        print(
            "Không tính được số trang mục lục (cần soffice + pdftotext); mở Word để Update Field."
        )
    print(f"Đã ghi {OUT}")


if __name__ == "__main__":
    main()
