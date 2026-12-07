import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

BASE = r"c:\Users\duong\Hoc\ATTTVBM"
ASSETS = os.path.join(BASE, "sdlog_final_dt071", "slide_assets")
OUT_PPTX = os.path.join(BASE, "BaoCao_DT071_Final.pptx")

# Exact palette from BaoCao_CuoiKy_SQLi_Cascade3Tang.pptx
DARK_NAVY = RGBColor(0x0F, 0x17, 0x2A)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
SKY = RGBColor(0x38, 0xBD, 0xF8)
LIGHT_BLUE = RGBColor(0x93, 0xC5, 0xFD)
CRIMSON = RGBColor(0xB9, 0x1C, 0x1C)
SLATE = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ROW_ALT = RGBColor(0xF8, 0xFA, 0xFC)
HILITE = RGBColor(0xDB, 0xEA, 0xFE)
GREEN = RGBColor(0x15, 0x80, 0x3D)

TOTAL_SLIDES = 23
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank_layout = prs.slide_layouts[6]

slide_num = 0


def add_chrome(slide, title, subtitle):
    global slide_num
    slide_num += 1

    # Top blue accent bar (exact geometry from reference)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    # Kicker
    tb_k = slide.shapes.add_textbox(Inches(0.35), Inches(0.16), Inches(4.5), Inches(0.35))
    p = tb_k.text_frame.paragraphs[0]
    p.text = "AT&BMHTTT • BÁO CÁO CUỐI KỲ"
    p.font.name = "Segoe UI"
    p.font.size = Pt(10)
    p.font.bold = True
    p.font.color.rgb = MUTED

    # Main Section Title (Crimson, matching reference)
    tb_t = slide.shapes.add_textbox(Inches(0.45), Inches(0.46), Inches(12.40), Inches(0.58))
    tf = tb_t.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Segoe UI"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = CRIMSON

    # Subtitle (❑ ..., Navy)
    tb_s = slide.shapes.add_textbox(Inches(0.45), Inches(1.02), Inches(12.40), Inches(0.38))
    tf = tb_s.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = f"❑ {subtitle}"
    p.font.name = "Segoe UI"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = DARK_NAVY

    # Page number (bottom-right)
    tb_p = slide.shapes.add_textbox(Inches(11.40), Inches(7.08), Inches(1.60), Inches(0.30))
    p = tb_p.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    p.text = f"Trang {slide_num} / {TOTAL_SLIDES}"
    p.font.name = "Segoe UI"
    p.font.size = Pt(10)
    p.font.color.rgb = MUTED


def add_bullets(slide, left, top, width, height, items, bullet="▪ ", font_size=14.5, space_after=10):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if isinstance(item, tuple):
            lead, body = item
            r1 = p.add_run()
            r1.text = bullet + lead + " "
            r1.font.name = "Segoe UI"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = DARK_NAVY
            r2 = p.add_run()
            r2.text = body
            r2.font.name = "Segoe UI"
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = SLATE
        else:
            r = p.add_run()
            r.text = bullet + item
            r.font.name = "Segoe UI"
            r.font.size = Pt(font_size)
            r.font.color.rgb = SLATE
    return tb


def add_caption(slide, text, top=6.52):
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(top), Inches(12.0), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = f"➤ {text}"
    r.font.name = "Segoe UI"
    r.font.size = Pt(12.5)
    r.font.bold = True
    r.font.color.rgb = DARK_NAVY


def add_picture_fit(slide, img_path, left, top, max_w, max_h):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(img_path, Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_table(slide, left, top, width, height, headers, rows, col_widths=None, font_size=10.5, highlight_rows=None):
    highlight_rows = highlight_rows or set()
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)

    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = DARK_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = "Segoe UI"
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p.alignment = PP_ALIGN.CENTER

    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            if r_idx in highlight_rows:
                cell.fill.fore_color.rgb = HILITE
            elif r_idx % 2 == 1:
                cell.fill.fore_color.rgb = ROW_ALT
            else:
                cell.fill.fore_color.rgb = WHITE
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.font.name = "Segoe UI"
            p.font.size = Pt(font_size)
            p.font.bold = (r_idx in highlight_rows) or (c_idx == 0)
            p.font.color.rgb = DARK_NAVY if (r_idx in highlight_rows) else SLATE
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
    return tbl


# ==============================================================================
# SLIDE 1: TITLE SLIDE (Exact dark-navy + sky-blue bar style)
# ==============================================================================
s1 = prs.slides.add_slide(blank_layout)
slide_num = 1
bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
bg.fill.solid()
bg.fill.fore_color.rgb = DARK_NAVY
bg.line.fill.background()

bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.80), Inches(1.35), Inches(1.60), Inches(0.08))
bar.fill.solid()
bar.fill.fore_color.rgb = SKY
bar.line.fill.background()

tb = s1.shapes.add_textbox(Inches(0.80), Inches(0.65), Inches(11.80), Inches(0.60))
p = tb.text_frame.paragraphs[0]
p.text = "HỌC PHẦN: AN TOÀN & BẢO MẬT HỆ THỐNG THÔNG TIN — BÁO CÁO ĐỒ ÁN CUỐI KỲ"
p.font.name = "Segoe UI"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = LIGHT_BLUE

tb = s1.shapes.add_textbox(Inches(0.80), Inches(1.75), Inches(11.80), Inches(2.60))
tf = tb.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
p.text = "DT071: BẢO VỆ BÍ MẬT VÀ THÔNG TIN NHẠY CẢM\nTRONG LOG ỨNG DỤNG BẰNG MODIFIED SDLOG\nVÀ STRUCTURED JSON REDACTION PIPELINE"
p.font.name = "Segoe UI"
p.font.size = Pt(31)
p.font.bold = True
p.font.color.rgb = WHITE

tb = s1.shapes.add_textbox(Inches(0.80), Inches(4.75), Inches(11.80), Inches(2.20))
tf = tb.text_frame
tf.word_wrap = True
for idx, line in enumerate([
    "• Bài báo nền: Aghili et al. (2026), SDLog — ACM TOSEM (DOI: 10.1145/3833386)",
    "• Mô hình đề xuất: Modified SDLog (CodeBERT + Residual BiLSTM 256×2 fp32 + Class-Weighted Focal Loss, +2.01% params)",
    "• Dữ liệu & Kiểm chứng: 4 miền LogHub (LOOCV & Few-shot) + 1.000 JSON App Logs (9 nhãn, + B-SECRET) + Paired Bootstrap 95% CI",
    "• Mã nguồn & Dashboard trực quan: https://github.com/Duongnguyen0808/DT071",
]):
    p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
    p.text = line
    p.font.name = "Segoe UI"
    p.font.size = Pt(14)
    p.font.color.rgb = BORDER
    p.space_after = Pt(7)

# ==============================================================================
# SLIDE 2: NỘI DUNG BÁO CÁO (Exact TOC slide)
# ==============================================================================
s2 = prs.slides.add_slide(blank_layout)
add_chrome(s2, "NỘI DUNG BÁO CÁO", "Cấu trúc 7 phần theo chuẩn nghiên cứu thực nghiệm")
add_bullets(s2, 0.70, 1.65, 11.90, 5.20, [
    ("1. Giới thiệu & Khảo sát công trình:", "Bối cảnh rò rỉ bí mật trong log, tổng hợp 6 công trình đã công bố chính thức (100% DOI xác thực Crossref) và 3 bộ dữ liệu."),
    ("2. Khoảng trống nghiên cứu & Mục tiêu:", "Nối trực tiếp 3 ý: Bài gốc SDLog còn thiếu gì → Mục tiêu nhóm làm thêm → Thực nghiệm chứng minh + Bản đồ tách bạch đóng góp."),
    ("3. Dữ liệu & Phương pháp:", "Phân bố LogHub & DT071 JSON Logs, kiểm tra 0% trùng lặp/rò rỉ, kiến trúc Modified SDLog, Class-Weighted Focal Loss và quy trình khóa Validation → Test."),
    ("4. Kết quả thực nghiệm:", "Bảng & biểu đồ 4 miền LogHub (RQ2/RQ3), kết quả DT071 (700 unseen logs), Kiểm định Paired Bootstrap 95% CI (B = 10.000) và Phân tích lỗi FP/FN."),
    ("5. Thảo luận • 6. Giới hạn • 7. Kết luận:", "Độ ổn định, ý nghĩa thực tiễn, giới hạn trung thực và hướng mở rộng."),
    ("Tài liệu tham khảo:", "10 công trình đã xuất bản chính thức (0 arXiv, 100% kiểm chứng DOI)."),
], bullet="", font_size=15, space_after=14)

# ==============================================================================
# SLIDE 3: 1. GIỚI THIỆU — XU HƯỚNG (Full-size figure slide)
# ==============================================================================
s3 = prs.slides.add_slide(blank_layout)
add_chrome(s3, "1. Giới thiệu", "Xu hướng các nghiên cứu bảo vệ thông tin nhạy cảm trong log (2002 – 2026)")
add_picture_fit(s3, os.path.join(ASSETS, "fig1_survey_trend.png"), 0.70, 1.48, 11.90, 4.95)
add_caption(s3, "Hình 1: Dịch chuyển từ ẩn danh hóa IP/Regex tĩnh sang mô hình ngôn ngữ tiền huấn luyện (CodeBERT) hiểu ngữ cảnh log.")

# ==============================================================================
# SLIDE 4: 1. GIỚI THIỆU — BẢNG KHẢO SÁT CÔNG TRÌNH (100% DOI)
# ==============================================================================
s4 = prs.slides.add_slide(blank_layout)
add_chrome(s4, "1. Giới thiệu", "Bảng 1. Tổng hợp các công trình đã công bố chính thức (100% DOI xác thực — Không dùng arXiv)")
add_table(
    s4, 0.45, 1.50, 12.43, 5.25,
    headers=["Công trình", "Xuất bản & DOI", "Phương pháp", "Dữ liệu", "Kết quả chính", "Hạn chế chính"],
    rows=[
        ["Xu et al. (2002)\nCryptoPAn", "IEEE ICNP 2002\n10.1109/ICNP.2002.1181415", "Mã hóa bảo toàn tiền tố theo bit", "Network / IP logs", "Ẩn danh IP giữ cấu trúc mạng", "Chỉ xử lý IP; dễ bị fingerprinting"],
        ["Varanda et al. (2021)", "JISA (Elsevier)\n10.1016/j.jisa.2021.103021", "Regex + HMAC-SHA256", "System / network logs", "Bảo toàn liên kết khi ẩn danh", "Phụ thuộc Regex, không hiểu ngữ cảnh"],
        ["Zhu et al. (2023)\nLogHub", "IEEE ISSRE 2023\n10.1109/ISSRE59848.2023.00071", "Chuẩn hóa benchmark log đa miền", "16–19 hệ thống (>77 GB)", "Chuẩn đánh giá phân tích log", "Chưa có sẵn nhãn nhạy cảm/bí mật"],
        ["Oqaily et al. (2024)\niCAT+", "IEEE TDSC 21(4)\n10.1109/TDSC.2023.3317806", "NLP dịch chính sách + ẩn danh", "Log có cấu trúc", "Linh hoạt theo yêu cầu", "Phụ thuộc schema cố định"],
        ["Aghili et al. (2025)", "ACM FSE 2025\n10.1145/3715779", "Khảo sát 25 bộ log & 45 kỹ sư", "25 bộ log & GDPR/CCPA", "Định nghĩa 9 thuộc tính nhạy cảm", "Chưa xây dựng mô hình tự động"],
        ["Aghili et al. (2026)\nSDLog (Bài nền)", "ACM TOSEM 2026\n10.1145/3833386", "CodeBERT + Linear + CE (2 tầng)", "32.000 log (16 tập LogHub)", "0-shot 92.9% F1;\n100-shot 98.4% F1", "Mất cân bằng lớp O (~87%) yếu Recall;\nchưa có B-SECRET & pipeline JSON"],
    ],
    col_widths=[1.75, 2.35, 1.98, 1.85, 1.95, 2.55],
    font_size=9.8,
    highlight_rows={5},
)

# ==============================================================================
# SLIDE 5: 1. GIỚI THIỆU — BẢNG BỘ DỮ LIỆU
# ==============================================================================
s5 = prs.slides.add_slide(blank_layout)
add_chrome(s5, "1. Giới thiệu", "Bảng 2. Tổng hợp các bộ dữ liệu liên quan và vai trò trong đề tài DT071")
add_table(
    s5, 0.45, 1.55, 12.43, 3.85,
    headers=["Bộ dữ liệu", "Nguồn gốc", "Quy mô", "Hệ nhãn", "Vai trò trong DT071"],
    rows=[
        ["LogHub (Zhu et al., 2023)", "16 hệ thống thực (Mobile, OS, Distributed, Server...)", ">77 GB log thô", "Chưa gán nhãn PII", "Nguồn log hệ thống thực tế đa miền"],
        ["SDLog-32K (Aghili et al., 2026)", "Trích 2.000 dòng/tập từ 16 tập LogHub", "32.000 dòng log", "8 nhãn Main + 3 nhãn Net (IOB)", "Đánh giá LOOCV & Few-shot trên 4 miền (Android, Mac, Spark, OpenSSH)"],
        ["DT071 JSON App Logs (Nhóm xây dựng)", "Tổng hợp có kiểm soát theo log JSON thực tế (9 templates)", "1.000 log JSON\n(200 / 100 / 700)", "9 nhãn (+ B-SECRET: API key, JWT, AWS, DB pass...)", "Kiểm chứng phát hiện bí mật ứng dụng, chống che nhầm từ khóa bẫy & đo Overhead"],
    ],
    col_widths=[2.45, 2.65, 1.65, 2.35, 3.33],
    font_size=11,
    highlight_rows={2},
)
add_caption(s5, "Kết hợp LogHub (đánh giá tổng quát hóa đa miền) và DT071 JSON Logs (đánh giá bảo vệ bí mật ứng dụng & chống che nhầm).", top=5.85)

# ==============================================================================
# SLIDE 6: KHOẢNG TRỐNG NGHIÊN CỨU — PHẦN 1
# ==============================================================================
s6 = prs.slides.add_slide(blank_layout)
add_chrome(s6, "KHOẢNG TRỐNG TRONG NGHIÊN CỨU BẢO VỆ LOG", "1. Hạn chế về kiến trúc mô hình & mất cân bằng lớp trong SDLog gốc")
add_bullets(s6, 0.75, 1.65, 11.80, 5.00, [
    ("Mất cân bằng lớp nghiêm trọng (~87% lớp O):", "Trong LogHub, gần 87% token là thông tin thường (O). SDLog gốc dùng CrossEntropyLoss đồng đều nên mô hình có xu hướng dự đoán bảo thủ → bỏ sót thực thể nhạy cảm (Recall thấp) trên miền chưa từng thấy."),
    ("Đầu phân loại Linear độc lập từng token:", "SDLog Main chỉ gắn 1 lớp Linear trực tiếp sau CodeBERT, thiếu lớp mô hình hóa phụ thuộc chuỗi hai chiều dọc theo ranh giới thực thể IOB."),
    ("Hiệu năng giảm sâu ở các miền khó:", "Khi đánh giá 0-shot LOOCV trên Mac (341 templates) và Spark (định danh phức tạp), Baseline SDLog tụt mạnh Recall và F1."),
], font_size=15, space_after=14)

# ==============================================================================
# SLIDE 7: KHOẢNG TRỐNG NGHIÊN CỨU — PHẦN 2
# ==============================================================================
s7 = prs.slides.add_slide(blank_layout)
add_chrome(s7, "KHOẢNG TRỐNG TRONG NGHIÊN CỨU BẢO VỆ LOG", "2. Hạn chế về phạm vi bí mật ứng dụng, pipeline che log & kiểm định thống kê")
add_bullets(s7, 0.75, 1.65, 11.80, 5.00, [
    ("Thiếu lớp bí mật ứng dụng (B-SECRET):", "Bộ LogHub và SDLog gốc chỉ tập trung vào PII hệ thống (IP, User, Path, ID...), hoàn toàn không có bí mật ứng dụng hiện đại như API key (sk_live_), AWS key (AKIA), JWT (eyJ...), GitHub PAT (ghp_), DB password."),
    ("Chưa có pipeline che log JSON & đo tỷ lệ che nhầm (FRR):", "Bài gốc dừng ở bước gán nhãn NER, chưa xử lý bảo toàn cấu trúc trường debug JSON và chưa đánh giá lỗi che nhầm trên từ khóa bẫy (token_ttl, password_policy, key_rotation_days)."),
    ("Thiếu kiểm định thống kê ghép cặp (Paired Bootstrap):", "Cần kiểm định khoảng tin cậy 95% CI ghép cặp khi so sánh mô hình học sâu với Regex baseline để khẳng định mức chênh lệch không do ngẫu nhiên."),
], font_size=15, space_after=14)

# ==============================================================================
# SLIDE 8: 2. MỤC TIÊU NGHIÊN CỨU & MẠCH CHỨNG MINH (NỐI 3 Ý)
# ==============================================================================
s8 = prs.slides.add_slide(blank_layout)
add_chrome(s8, "2. Mục tiêu nghiên cứu & Mạch chứng minh thực nghiệm", "Nối kết trực tiếp: Bài gốc thiếu gì → Mục tiêu làm thêm → Thực nghiệm chứng minh")
add_bullets(s8, 0.70, 1.60, 12.00, 5.20, [
    ("Mục tiêu 1 — Cải tiến kiến trúc Modified SDLog:", "Bổ sung Residual BiLSTM (256×2, fp32) + LayerNorm + Class-Weighted Focal Loss (+2.01% tham số) để khắc phục mất cân bằng lớp ~87% O và nâng Recall/F1 đa miền.\n→ Chứng minh bằng: Thực nghiệm LOOCV 0-shot & RQ3 Few-shot công bằng trên 4 miền LogHub (Android, Mac, Spark, OpenSSH)."),
    ("Mục tiêu 2 — Mở rộng bảo vệ bí mật ứng dụng & JSON Redaction Pipeline:", "Transfer Learning 8 → 9 nhãn (+ B-SECRET) trên bộ 1.000 log JSON có tách thực thể & 3 unseen templates, xây dựng pipeline che giữ cấu trúc JSON.\n→ Chứng minh bằng: Đánh giá trên 700 unseen test logs với 4 chỉ số cốt lõi (F1, Secret Recall, FRR, Overhead) và Kiểm định Paired Bootstrap 95% CI (B = 10.000)."),
], bullet="✓ ", font_size=15, space_after=18)

# ==============================================================================
# SLIDE 9: 2. BẢN ĐỒ TÁCH BẠCH ĐÓNG GÓP
# ==============================================================================
s9 = prs.slides.add_slide(blank_layout)
add_chrome(s9, "2. Mục tiêu nghiên cứu & Phạm vi đóng góp", "Bảng 3. Tách bạch rõ phần Tái lập từ SDLog vs phần Nhóm tự phát triển (DT071)")
add_table(
    s9, 0.45, 1.55, 12.43, 5.10,
    headers=["Hạng mục", "Tác giả SDLog (TOSEM 2026)", "Nhóm tái lập (có chọn lọc)", "Nhóm tự phát triển & mở rộng (DT071)"],
    rows=[
        ["Dữ liệu", "16 tập LogHub (32.000 log,\n8 nhãn Main + 3 nhãn Net)", "4 miền đại diện LogHub\n(Android, Mac, Spark, OpenSSH)", "Tự sinh 1.000 log JSON ứng dụng có nhãn thứ 9 B-SECRET + từ khóa bẫy (3 unseen templates)"],
        ["Mô hình", "CodeBERT + Linear + CE\n(2 tầng Main & Net)", "Baseline SDLog Main (124.06M)\n+ Regex 8 mẫu (500 hoán vị)", "Modified SDLog (Residual BiLSTM + Focal Loss, 126.56M, +2.01%) & Transfer 8 → 9 nhãn"],
        ["Đầu ra &\nĐánh giá", "Gán nhãn token\n(Precision / Recall / F1)", "Giữ nguyên hàm đo gốc\ncompute_metrics_entity(p_match=True)", "Structured JSON Redaction Pipeline + Secret Recall, FRR, Overhead + Paired Bootstrap 95% CI"],
        ["Kết quả\ntiêu biểu", "RQ2 4 miền TB: 73.83% F1;\nOverall 16 tập: 92.9% (0-shot)", "Android RQ2: 81.90% F1;\nTB 4 miền cùng máy: 60.22% F1", "TB 4 miền RQ2: 70.24% (+10.02% F1, +11.30% R);\nMac 63.86% (vượt tác giả +8.46%); DT071: 98.26% F1"],
    ],
    col_widths=[1.45, 3.15, 3.20, 4.63],
    font_size=10.8,
    highlight_rows={3},
)

# ==============================================================================
# SLIDE 10: 3. DỮ LIỆU & PHƯƠNG PHÁP — PHÂN BỐ DỮ LIỆU (Full-size figure)
# ==============================================================================
s10 = prs.slides.add_slide(blank_layout)
add_chrome(s10, "3. Dữ liệu và Phương pháp", "Phân bố dữ liệu LogHub (4 miền đại diện) và DT071 Structured JSON App Logs")
add_picture_fit(s10, os.path.join(ASSETS, "fig2_data_distribution.png"), 0.65, 1.48, 12.00, 4.95)
add_caption(s10, "Hình 2: Mất cân bằng lớp mạnh trên LogHub (~87% lớp O) và phân bố đồng đều giữa Train/Val/Test (29.8% / 29.5% / 33.1% nhạy cảm) trên DT071.")

# ==============================================================================
# SLIDE 11: 3. DỮ LIỆU & PHƯƠNG PHÁP — CHỐNG RÒ RỈ & KIỂM TRA TRÙNG LẶP
# ==============================================================================
s11 = prs.slides.add_slide(blank_layout)
add_chrome(s11, "3. Dữ liệu và Phương pháp", "Tiền xử lý, Loại trùng (Deduplication) & Kiểm tra chống rò rỉ dữ liệu")
add_bullets(s11, 0.55, 1.50, 12.20, 2.35, [
    ("LogHub (LOOCV theo miền hệ thống):", "Giữ 100% miền đích (2.000 dòng) làm Test chưa từng thấy; 15 miền còn lại chia 90% Train (27.000) / 10% Val (3.000), seed = 42."),
    ("DT071 JSON Logs (200 Train / 100 Val / 700 Test):", "Tách rời hoàn toàn từ vựng users, hosts, urls, paths, services giữa Train/Val và Test; bổ sung 3 unseen templates (6, 7, 8) chỉ xuất hiện ở Test."),
], font_size=13.5, space_after=8)
add_table(
    s11, 0.55, 3.85, 12.23, 2.65,
    headers=["Hạng mục kiểm toán dữ liệu (data_audit_summary.json)", "Train (n=200)", "Val (n=100)", "Test (n=700)", "Kết luận"],
    rows=[
        ["Số mẫu trùng nội bộ (Internal duplicates)", "0 / 200 (0%)", "0 / 100 (0%)", "0 / 700 (0%)", "Sạch hoàn toàn"],
        ["Giao với tập Test (Train ∩ Test, Val ∩ Test)", "0 mẫu", "0 mẫu", "—", "0% rò rỉ vào Test"],
        ["Tỷ lệ token nhạy cảm / lớp O", "29.79% / 70.21%", "29.51% / 70.49%", "33.05% / 66.95%", "Phân bố đồng đều"],
    ],
    col_widths=[4.30, 1.95, 1.95, 1.95, 2.08],
    font_size=11.5,
    highlight_rows={1},
)

# ==============================================================================
# SLIDE 12: 3. KIẾN TRÚC MODIFIED SDLOG (Full-size figure)
# ==============================================================================
s12 = prs.slides.add_slide(blank_layout)
add_chrome(s12, "3. Dữ liệu và Phương pháp", "Kiến trúc đề xuất: Modified SDLog (CodeBERT + Residual BiLSTM + LayerNorm)")
add_picture_fit(s12, os.path.join(ASSETS, "fig3_arch_modified_sdlog.png"), 0.65, 1.48, 12.00, 4.95)
add_caption(s12, "Hình 3: Bổ sung Residual BiLSTM (256×2, fp32) + Linear(512→768) + Residual + LayerNorm trên Tầng 1 SDLog Main (chỉ +2.01% tham số: 124.06M → 126.56M).")

# ==============================================================================
# SLIDE 13: 3. HÀM MẤT MÁT & PIPELINE CHE BÍ MẬT JSON
# ==============================================================================
s13 = prs.slides.add_slide(blank_layout)
add_chrome(s13, "3. Dữ liệu và Phương pháp", "Hàm mất mát Class-Weighted Focal Loss & Structured JSON Redaction Pipeline")
add_bullets(s13, 0.55, 1.45, 12.20, 1.65, [
    ("Class-Weighted Focal Loss:", "L = − α_y · (1 − p_t)^γ · log(p_t)   với γ = 1.5, w_O = 1.0, w_sensitive = 2.5, w_B-SECRET = 3.0 — giảm trọng số token O dễ đoán, tập trung vào thực thể nhạy cảm hiếm."),
    ("Transfer Learning 8 → 9 nhãn:", "Kế thừa trọng số từ LogHub, mở rộng thêm nhãn B-SECRET và đồng bộ che cấu trúc JSON (key=<REDACTED_...>)."),
], font_size=13, space_after=6)
add_picture_fit(s13, os.path.join(ASSETS, "fig4_pipeline_redaction.png"), 0.55, 3.15, 12.23, 3.30)
add_caption(s13, "Hình 4: Quy trình phát hiện và che bí mật bảo toàn cấu trúc JSON & trường debug (không che nhầm từ khóa bẫy).", top=6.52)

# ==============================================================================
# SLIDE 14: 3. QUY TRÌNH KHÓA MÔ HÌNH TRÊN VALIDATION & ĐÁNH GIÁ CÔNG BẰNG
# ==============================================================================
s14 = prs.slides.add_slide(blank_layout)
add_chrome(s14, "3. Dữ liệu và Phương pháp", "Quy trình khóa mô hình trên Validation trước khi Test & Bộ tiêu chí đánh giá công bằng")
add_bullets(s14, 0.70, 1.60, 11.90, 5.10, [
    ("Bước 1 — Huấn luyện đồng nhất (Train):", "Baseline SDLog và Modified SDLog chạy cùng hạt giống (seed = 42), cùng tập chia Train/Val/Test và cùng cấu hình mixed precision fp16, batch size 8, AdamW."),
    ("Bước 2 — Khóa mô hình trên Validation (Model Locking):", "Chọn và khóa cứng best_checkpoint dựa hoàn toàn vào eval_loss thấp nhất trên tập Validation (load_best_model_at_end=True). Tuyệt đối không nhìn tập Test để chỉnh siêu tham số."),
    ("Bước 3 — Đánh giá 1 lần trên Test độc lập:", "Với bài toán NER đa lớp (8–9 nhãn), nhãn dự đoán lấy bằng argmax trực tiếp (không tune hậu kỳ trên Test)."),
    ("Thước đo công bằng & Kiểm định thống kê:", "Giữ nguyên hàm compute_metrics_entity(p_match=True) từ SDLog/utils/eval.py; bổ sung Secret Recall, False Redaction Rate (FRR), Overhead (ms/log, VRAM, #Params) và Paired Bootstrap 95% CI (B = 10.000)."),
], font_size=14.5, space_after=14)

# ==============================================================================
# SLIDE 15: 4. KẾT QUẢ THỰC NGHIỆM — BẢNG RQ2 4 MIỀN LOGHUB
# ==============================================================================
s15 = prs.slides.add_slide(blank_layout)
add_chrome(s15, "4. Kết quả thực nghiệm", "Bảng 4. Kết quả 0-shot LOOCV (RQ2) trên 4 miền LogHub — Khóa Best Val Loss trước khi Test")
add_table(
    s15, 0.45, 1.50, 12.43, 4.75,
    headers=["Tập dữ liệu", "Mô hình", "#Params", "Best Val Loss", "Test P (%)", "Test R (%)", "Test F1 (%)", "VRAM (MB)", "ΔF1 vs Baseline"],
    rows=[
        ["Android", "Baseline SDLog (fp32, bs=2)", "124.06M", "0.00242", "91.79", "73.93", "81.90", "2,413", "—"],
        ["Android", "Modified SDLog (fp16, bs=8)", "126.56M", "0.00258", "74.46", "94.16", "83.16", "3,415", "+1.26%"],
        ["Mac", "Baseline SDLog (fp16, bs=8)", "124.06M", "0.00257", "51.24", "61.28", "55.81", "4,305", "—"],
        ["Mac", "Modified SDLog (fp16, bs=8)", "126.56M", "0.00237", "63.72", "64.01", "63.86", "4,385", "+8.05% (vượt tác giả +8.46%)"],
        ["Spark", "Baseline SDLog (fp16, bs=8)", "124.06M", "0.00251", "30.93", "14.32", "19.58", "4,301", "—"],
        ["Spark", "Modified SDLog (fp16, bs=8)", "126.56M", "0.00279", "90.07", "33.20", "48.52", "4,395", "+28.94%"],
        ["OpenSSH", "Baseline SDLog (fp16, bs=8)", "124.06M", "0.00217", "100.00", "71.80", "83.59", "4,300", "—"],
        ["OpenSSH", "Modified SDLog (fp16, bs=8)", "126.56M", "0.00222", "98.97", "75.14", "85.42", "4,393", "+1.83%"],
        ["TB Macro 4 tập", "Baseline SDLog (cùng máy)", "124.06M", "—", "68.49", "55.33", "60.22", "—", "—"],
        ["TB Macro 4 tập", "Modified SDLog (cùng máy)", "126.56M", "—", "81.81", "66.63", "70.24", "—", "+10.02% F1 / +11.30% R"],
    ],
    col_widths=[1.35, 2.35, 0.95, 1.15, 0.95, 0.95, 1.00, 1.05, 2.68],
    font_size=9.8,
    highlight_rows={1, 3, 5, 7, 9},
)
add_caption(s15, "Modified SDLog thắng Baseline trên cả 4/4 miền (+10.02% Macro F1, +11.30% Recall). Trên Android_2k, Regex 8 mẫu (500 hoán vị) chỉ đạt 41.16%–42.45% F1.", top=6.42)

# ==============================================================================
# SLIDE 16: 4. BIỂU ĐỒ RQ2 (4 MIỀN) & RQ3 (FEW-SHOT)
# ==============================================================================
s16 = prs.slides.add_slide(blank_layout)
add_chrome(s16, "4. Kết quả thực nghiệm", "Biểu đồ so sánh 4 miền LogHub (RQ2) và Thích nghi ít mẫu (RQ3 Few-shot)")
add_picture_fit(s16, os.path.join(ASSETS, "fig5_rq2_4domains.png"), 0.45, 1.48, 6.10, 4.90)
add_picture_fit(s16, os.path.join(ASSETS, "fig6_rq3_fewshot.png"), 6.75, 1.48, 6.10, 4.90)
add_caption(s16, "Hình 5 & Hình 6: Modified SDLog bứt phá mạnh ở 0-shot (Mac +8.05%, Spark +28.94%) và nhanh chóng đạt >90% F1 khi fine-tune 20–100 mẫu.")

# ==============================================================================
# SLIDE 17: 4. KẾT QUẢ DT071 TRÊN 700 UNSEEN JSON APP LOGS
# ==============================================================================
s17 = prs.slides.add_slide(blank_layout)
add_chrome(s17, "4. Kết quả thực nghiệm", "Bảng 5. Hiệu năng phát hiện bí mật & che log trên 700 unseen JSON app logs (DT071)")
add_table(
    s17, 0.45, 1.48, 12.43, 1.95,
    headers=["Phương pháp", "#Params", "P (%)", "R (%)", "F1 (%)", "Secret Recall", "Secret Leakage", "FRR (Che nhầm O)", "Overhead"],
    rows=[
        ["Regex Baseline", "—", "82.46", "90.15", "86.13", "100.00%", "0.00%", "9.4657% (473 FP)", "0.072 ms"],
        ["Zero-shot Modified SDLog (8 nhãn)", "126.56M", "100.00", "45.07", "62.14", "0.00%", "100.00%", "0.0000% (0 FP)", "—"],
        ["Fine-tuned DT071 Modified SDLog (9 nhãn)", "126.56M", "98.18", "98.34", "98.26", "99.79%", "0.21%", "0.9005% (45 FP)", "15.921 ms (62.8/s)"],
    ],
    col_widths=[3.10, 0.95, 0.85, 0.85, 0.85, 1.25, 1.25, 1.70, 1.63],
    font_size=10,
    highlight_rows={2},
)
add_picture_fit(s17, os.path.join(ASSETS, "fig7_dt071_results.png"), 0.55, 3.52, 12.23, 2.95)
add_caption(s17, "Hình 7: Fine-tuned DT071 Modified SDLog đạt 98.26% F1, bắt 99.79% bí mật và giảm tỷ lệ che nhầm FRR hơn 10 lần so với Regex (9.47% → 0.90%).")

# ==============================================================================
# SLIDE 18: 4. KIỂM ĐỊNH THỐNG KÊ: PAIRED BOOTSTRAP 95% CI
# ==============================================================================
s18 = prs.slides.add_slide(blank_layout)
add_chrome(s18, "4. Kết quả thực nghiệm", "Thống kê suy luận: Kiểm định Paired Bootstrap 95% CI (B = 10.000, n = 700 unseen logs)")
add_table(
    s18, 0.45, 1.48, 12.43, 2.10,
    headers=["Chỉ số (Modified DT071 − Regex Baseline)", "Modified DT071", "Regex Baseline", "Chênh lệch (Δ)", "95% CI (pp)", "p-value", "Kết luận"],
    rows=[
        ["Precision", "98.18%", "82.46%", "+15.72 pp", "[+14.34, +16.98]", "0.0001", "Có ý nghĩa thống kê"],
        ["Recall", "98.34%", "90.15%", "+8.19 pp", "[+7.27, +9.09]", "0.0001", "Có ý nghĩa thống kê"],
        ["F1-Score", "98.26%", "86.13%", "+12.12 pp", "[+11.34, +12.87]", "0.0001", "Có ý nghĩa thống kê"],
        ["False Redaction Rate (FRR)", "0.9005%", "9.4657%", "−8.57 pp", "[−9.43, −7.67]", "0.0001", "Giảm che nhầm rõ rệt"],
    ],
    col_widths=[3.45, 1.40, 1.40, 1.35, 1.85, 0.98, 2.00],
    font_size=10.5,
    highlight_rows={2, 3},
)
add_picture_fit(s18, os.path.join(ASSETS, "fig8_paired_bootstrap.png"), 0.55, 3.65, 12.23, 2.85)
add_caption(s18, "Hình 8: Toàn bộ 4 khoảng tin cậy 95% CI tách biệt hoàn toàn khỏi mốc 0 (p = 0.0001), khẳng định độ vượt trội có ý nghĩa thống kê chặt chẽ.")

# ==============================================================================
# SLIDE 19: 4. ỔN ĐỊNH 3 SEEDS {11, 22, 33} & ĐÁNH ĐỔI HIỆU NĂNG VS TỐC ĐỘ
# ==============================================================================
s19_seed = prs.slides.add_slide(blank_layout)
add_chrome(s19_seed, "4. Kết quả thực nghiệm", "Đánh giá độ ổn định qua 3 Seeds {11, 22, 33} & Hiệu năng vs Tốc độ trên RTX 3050")
add_table(
    s19_seed, 0.45, 1.46, 12.43, 2.05,
    headers=["Phương pháp (train từ đầu 200 log, 3 seeds)", "#Params", "F1 (Mean±Std)", "Secret Recall", "FRR (Che nhầm)", "Tốc độ (ms/log)", "Peak VRAM"],
    rows=[
        ["Regex Baseline (tất định)", "—", "86.13%", "100.00%", "9.47%", "0.08 ms", "0 MB"],
        ["DistilRoBERTa (6-layer nhẹ)", "81.53M", "92.04 ± 1.39%", "81.93 ± 5.98%", "4.17 ± 0.83%", "18.48 ms", "1,580 MB"],
        ["CodeBERT gốc (Vanilla SDLog)", "124.06M", "92.80 ± 0.66%", "87.57 ± 0.00%", "4.00 ± 0.97%", "44.33 ms", "2,391 MB"],
        ["Modified SDLog (from scratch, peak 94.96%)", "126.56M", "91.55 ± 3.02%", "87.57 ± 0.00%", "3.82 ± 1.80%", "26.92 ms", "2,444 MB"],
    ],
    col_widths=[3.65, 1.05, 1.65, 1.60, 1.55, 1.50, 1.43],
    font_size=10,
    highlight_rows={3},
)
add_picture_fit(s19_seed, os.path.join(ASSETS, "fig9_seed_stability_overhead.png"), 0.50, 3.58, 12.33, 2.90)
add_caption(s19_seed, "Hình 9: Train từ đầu trên 200 log chỉ đạt ~91.6–92.8% F1, chứng minh Transfer Learning từ LogHub (32K log → 98.26% F1, 99.79% Secret Recall) mang tính quyết định.")

# ==============================================================================
# SLIDE 20: 4. PHÂN TÍCH LỖI THỰC TẾ (ERROR ANALYSIS)
# ==============================================================================
s19 = prs.slides.add_slide(blank_layout)
add_chrome(s19, "4. Kết quả thực nghiệm", "Phân tích lỗi thực tế (Error Analysis) trên DT071 và LogHub")
add_bullets(s19, 0.70, 1.55, 11.95, 5.20, [
    ("Trên 700 log test DT071 (45 FP & 41 FN — trích từ redacted_test_logs.jsonl):", ""),
    ("100% lỗi FP (45/45) rơi vào đúng 1 từ khóa mới:", "Từ khóa 'x-api-key' đứng tách rời trước AKIA... trong unseen template 7 (khi train api_key=sk_live_... dính liền 1 token). 0/45 lỗi rơi vào từ khóa bẫy (token_ttl, password_policy, key_rotation_days, secret_scheme)."),
    ("Chỉ 2/941 FN trên B-SECRET (0.21% rò rỉ):", "Cả 2 đều là client_secret=cs_... trong unseen template 6 (tiền tố cs_ chưa từng xuất hiện trong tập train)."),
    ("39 FN còn lại:", "Đều là B-USER → O sau từ khóa ngữ cảnh mới 'principal <user>' (train chỉ có 'user' và 'by')."),
    ("Hành vi trên LogHub:", "Spark Baseline tụt mạnh (19.58%) do fp16 + mất cân bằng lớp bỏ sót B-ID, Modified SDLog cứu lên 48.52% (+28.94%). Trên Mac RQ3 100-shot, w_sensitive=2.5 tạo trade-off nhỏ (82.15% vs 88.13%)."),
], font_size=14, space_after=11)

# ==============================================================================
# SLIDE 20: 5. THẢO LUẬN • 6. GIỚI HẠN • 7. KẾT LUẬN
# ==============================================================================
s20 = prs.slides.add_slide(blank_layout)
add_chrome(s20, "5. Thảo luận • 6. Giới hạn • 7. Kết luận", "Tổng hợp giá trị thực tiễn, giới hạn trung thực và đóng góp cốt lõi của DT071")
add_bullets(s20, 0.70, 1.55, 11.95, 5.30, [
    ("5. Thảo luận hiệu quả vận hành:", "Modified SDLog chỉ tăng +2.01% tham số nhưng nâng TB 4 miền LogHub thêm +10.02% F1 (+11.30% Recall), giảm FRR trên DT071 từ 9.47% xuống 0.90% với độ trễ 15.92 ms/log (62.81 logs/s)."),
    ("6. Giới hạn trung thực:", "(i) Bộ DT071 là dữ liệu tổng hợp có kiểm soát (9 templates), cần kiểm thử thêm trên log production thực tế; (ii) Các lượt train chạy 1 seed cố định (seed = 42), Android chưa chạy Baseline RQ3; (iii) Có thể tối ưu độ trễ bằng DistilRoBERTa / lượng tử hóa ONNX INT8."),
    ("7. Kết luận — 3 đóng góp chính:", "(1) Kiến trúc Modified SDLog vượt Baseline trên 4/4 miền LogHub (Mac vượt tác giả +8.46%); (2) Mở rộng 9 nhãn (+ B-SECRET) & JSON Redaction Pipeline đạt 98.26% F1, 99.79% Secret Recall; (3) Quy trình khóa Validation → Test, 0% rò rỉ dữ liệu và kiểm định Paired Bootstrap 95% CI (p = 0.0001)."),
], font_size=14.5, space_after=15)

# ==============================================================================
# SLIDE 21: TÀI LIỆU THAM KHẢO (100% DOI KIỂM CHỨNG)
# ==============================================================================
s21 = prs.slides.add_slide(blank_layout)
add_chrome(s21, "TÀI LIỆU THAM KHẢO", "100% bài báo đã xuất bản chính thức — Đã kiểm chứng DOI qua Crossref (Không dùng arXiv)")
refs = [
    "[1] R. Aghili et al. (2026). SDLog: A Deep Learning Framework for Detecting Sensitive Information in Software Logs. ACM TOSEM. DOI: 10.1145/3833386",
    "[2] R. Aghili, H. Li, F. Khomh (2025). Protecting Privacy in Software Logs: What Should Be Anonymized? Proc. ACM Softw. Eng. (FSE). DOI: 10.1145/3715779",
    "[3] J. Zhu et al. (2023). Loghub: A Large Collection of System Log Datasets for AI-Driven Log Analytics. IEEE ISSRE, pp. 355–366. DOI: 10.1109/ISSRE59848.2023.00071",
    "[4] Z. Feng et al. (2020). CodeBERT: A Pre-Trained Model for Programming and Natural Languages. Findings of EMNLP, pp. 1536–1547. DOI: 10.18653/v1/2020.findings-emnlp.139",
    "[5] T.-Y. Lin et al. (2017). Focal Loss for Dense Object Detection. IEEE ICCV, pp. 2999–3007. DOI: 10.1109/ICCV.2017.324",
    "[6] G. Lample et al. (2016). Neural Architectures for Named Entity Recognition. NAACL-HLT, pp. 260–270. DOI: 10.18653/v1/N16-1030",
    "[7] M. Oqaily et al. (2024). iCAT+: An Interactive Customizable Anonymization Tool Using Automated Translation Through Deep Learning. IEEE TDSC, 21(4). DOI: 10.1109/TDSC.2023.3317806",
    "[8] A. Varanda et al. (2021). Log Pseudonymization: Privacy Maintenance in Practice. J. Inf. Secur. Appl., Vol. 63, 103021. DOI: 10.1016/j.jisa.2021.103021",
    "[9] J. Xu et al. (2002). Prefix-Preserving IP Address Anonymization. 10th IEEE ICNP, pp. 280–289. DOI: 10.1109/ICNP.2002.1181415",
    "[10] T. Wolf et al. (2020). Transformers: State-of-the-Art Natural Language Processing. EMNLP System Demonstrations, pp. 38–45. DOI: 10.18653/v1/2020.emnlp-demos.6",
]
tb = s21.shapes.add_textbox(Inches(0.55), Inches(1.48), Inches(12.23), Inches(5.45))
tf = tb.text_frame
tf.word_wrap = True
for i, ref in enumerate(refs):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    p.text = ref
    p.font.name = "Segoe UI"
    p.font.size = Pt(11.3)
    p.font.color.rgb = SLATE
    p.space_after = Pt(5.5)

# ==============================================================================
# SLIDE 22: THANK YOU (Matching dark-navy style)
# ==============================================================================
s22 = prs.slides.add_slide(blank_layout)
slide_num = 23
bg = s22.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
bg.fill.solid()
bg.fill.fore_color.rgb = DARK_NAVY
bg.line.fill.background()

bar = s22.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.86), Inches(2.25), Inches(1.60), Inches(0.08))
bar.fill.solid()
bar.fill.fore_color.rgb = SKY
bar.line.fill.background()

tb = s22.shapes.add_textbox(Inches(1.0), Inches(2.60), Inches(11.33), Inches(1.1))
p = tb.text_frame.paragraphs[0]
p.alignment = PP_ALIGN.CENTER
p.text = "TRÂN TRỌNG CẢM ƠN!"
p.font.name = "Segoe UI"
p.font.size = Pt(42)
p.font.bold = True
p.font.color.rgb = WHITE

tb2 = s22.shapes.add_textbox(Inches(1.0), Inches(3.95), Inches(11.33), Inches(1.2))
tf2 = tb2.text_frame
tf2.word_wrap = True
p2 = tf2.paragraphs[0]
p2.alignment = PP_ALIGN.CENTER
p2.text = "DT071 — Bảo vệ bí mật và thông tin nhạy cảm trong log ứng dụng\nGitHub & Dashboard HTML: https://github.com/Duongnguyen0808/DT071"
p2.font.name = "Segoe UI"
p2.font.size = Pt(15)
p2.font.color.rgb = LIGHT_BLUE

prs.save(OUT_PPTX)
print("Saved PPTX:", OUT_PPTX, "| Slides:", len(prs.slides))
