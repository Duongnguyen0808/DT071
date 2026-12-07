import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE = r"c:\Users\duong\Hoc\ATTTVBM"
ASSETS = os.path.join(BASE, "sdlog_final_dt071", "slide_assets")
OUT_PPTX = os.path.join(BASE, "BaoCao_DT071_Final.pptx")

NAVY = RGBColor(0x1B, 0x36, 0x5D)
CRIMSON = RGBColor(0xB9, 0x1C, 0x1C)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x15, 0x80, 0x3D)
ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)
HILITE = RGBColor(0xEC, 0xFD, 0xF5)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank_layout = prs.slide_layouts[6]

slide_num = 0


def add_header(slide, title, section_tag=""):
    global slide_num
    slide_num += 1
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.1))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    # Section tag (left)
    if section_tag:
        tb_tag = slide.shapes.add_textbox(Inches(0.5), Inches(0.18), Inches(4.5), Inches(0.32))
        tf = tb_tag.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = section_tag.upper()
        p.font.name = "Segoe UI"
        p.font.size = Pt(10)
        p.font.bold = True
        p.font.color.rgb = CRIMSON

    # Main title
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.45), Inches(12.3), Inches(0.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Segoe UI"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = NAVY

    # Divider line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(1.08), Inches(12.333), Inches(0.025))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()

    # Footer
    tb_f = slide.shapes.add_textbox(Inches(0.5), Inches(7.08), Inches(10.0), Inches(0.3))
    p = tb_f.text_frame.paragraphs[0]
    p.text = "DT071 — Bảo vệ bí mật và thông tin nhạy cảm trong log ứng dụng  |  HUTECH"
    p.font.name = "Segoe UI"
    p.font.size = Pt(9.5)
    p.font.color.rgb = MUTED

    tb_n = slide.shapes.add_textbox(Inches(11.8), Inches(7.08), Inches(1.0), Inches(0.3))
    p = tb_n.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    p.text = f"{slide_num} / 20"
    p.font.name = "Segoe UI"
    p.font.size = Pt(9.5)
    p.font.bold = True
    p.font.color.rgb = NAVY


def add_bullets(slide, left, top, width, height, items, font_size=14, space_after=8):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if isinstance(item, tuple):
            lead, body = item
            r1 = p.add_run()
            r1.text = "• " + lead + " "
            r1.font.name = "Segoe UI"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = NAVY
            r2 = p.add_run()
            r2.text = body
            r2.font.name = "Segoe UI"
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = SLATE
        else:
            r = p.add_run()
            r.text = "• " + item
            r.font.name = "Segoe UI"
            r.font.size = Pt(font_size)
            r.font.color.rgb = SLATE
    return tb


def add_box(slide, left, top, width, height, title, bullets, accent=NAVY, font_size=13):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = LIGHT_BG
    shape.line.color.rgb = BORDER
    shape.line.width = Pt(1)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb_t = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.15), Inches(width - 0.36), Inches(0.4))
    p = tb_t.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Segoe UI"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = accent

    add_bullets(slide, left + 0.18, top + 0.58, width - 0.36, height - 0.68, bullets, font_size=font_size, space_after=6)


def add_table(slide, left, top, width, height, headers, rows, col_widths=None, font_size=10.5, highlight_rows=None):
    highlight_rows = highlight_rows or set()
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)

    # Header
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = "Segoe UI"
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p.alignment = PP_ALIGN.CENTER

    # Rows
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
            p.font.color.rgb = NAVY if (r_idx in highlight_rows) else SLATE
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
    return tbl


def add_picture_fit(slide, img_path, left, top, max_w, max_h):
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(img_path, Inches(x), Inches(y), width=Inches(w), height=Inches(h))


# ==============================================================================
# SLIDE 1: TITLE SLIDE
# ==============================================================================
s1 = prs.slides.add_slide(blank_layout)
slide_num = 1
bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
bg.fill.solid()
bg.fill.fore_color.rgb = NAVY
bg.line.fill.background()

accent_strip = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.35), Inches(7.5))
accent_strip.fill.solid()
accent_strip.fill.fore_color.rgb = CRIMSON
accent_strip.line.fill.background()

tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.1), Inches(11.3), Inches(0.6))
p = tb.text_frame.paragraphs[0]
p.text = "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ TP.HCM (HUTECH)  •  BÁO CÁO ĐỒ ÁN MÔN HỌC"
p.font.name = "Segoe UI"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

tb = s1.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(11.3), Inches(1.8))
tf = tb.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
p.text = "DT071: Bảo vệ bí mật và thông tin nhạy cảm\ntrong log ứng dụng"
p.font.name = "Segoe UI"
p.font.size = Pt(38)
p.font.bold = True
p.font.color.rgb = WHITE

tb = s1.shapes.add_textbox(Inches(1.0), Inches(4.0), Inches(11.3), Inches(1.0))
tf = tb.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
p.text = "Cải tiến kiến trúc SDLog (CodeBERT + Residual BiLSTM + Class-Weighted Focal Loss)\nvà xây dựng Structured JSON Redaction Pipeline bảo vệ bí mật ứng dụng"
p.font.name = "Segoe UI"
p.font.size = Pt(18)
p.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

tb = s1.shapes.add_textbox(Inches(1.0), Inches(5.6), Inches(11.3), Inches(1.2))
tf = tb.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
p.text = "Bài báo nền: Aghili et al. (2026), SDLog — ACM TOSEM (DOI: 10.1145/3833386)"
p.font.name = "Segoe UI"
p.font.size = Pt(13)
p.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
p2 = tf.add_paragraph()
p2.text = "Repository: https://github.com/Duongnguyen0808/DT071"
p2.font.name = "Segoe UI"
p2.font.size = Pt(13)
p2.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

# ==============================================================================
# SLIDE 2: 1. GIỚI THIỆU & ĐẶT VẤN ĐỀ
# ==============================================================================
s2 = prs.slides.add_slide(blank_layout)
add_header(s2, "1. Giới thiệu & Đặt vấn đề", "Phần 1 • Giới thiệu")
add_bullets(s2, 0.5, 1.3, 5.8, 5.4, [
    ("Vai trò của log phần mềm:", "Nguồn dữ liệu cốt lõi cho gỡ lỗi, giám sát vận hành và AIOps."),
    ("Rủi ro rò rỉ dữ liệu nhạy cảm:", "Log thường chứa PII (username, IP, ID), đường dẫn hệ thống và đặc biệt là bí mật ứng dụng (API key, JWT/Bearer, AWS key, DB password)."),
    ("Áp lực pháp lý:", "GDPR, CCPA, HIPAA yêu cầu ẩn danh hóa trước khi lưu trữ hoặc chia sẻ log."),
    ("Hạn chế của Regex thủ công:", "Tốn công viết quy tắc, xung đột thứ tự chạy, không hiểu ngữ cảnh nên gây che nhầm cao trên từ khóa nhiễu (vd: token_ttl, password_policy)."),
    ("Xu hướng học sâu:", "Chuyển từ mã hóa/Regex tĩnh sang mô hình ngôn ngữ tiền huấn luyện (CodeBERT) gắn nhãn chuỗi token theo ngữ cảnh."),
], font_size=14, space_after=10)
add_picture_fit(s2, os.path.join(ASSETS, "fig1_survey_trend.png"), 6.5, 1.25, 6.3, 5.5)

# ==============================================================================
# SLIDE 3: 1. KHẢO SÁT CÔNG TRÌNH ĐÃ CÔNG BỐ (100% DOI)
# ==============================================================================
s3 = prs.slides.add_slide(blank_layout)
add_header(s3, "Khảo sát các công trình đã công bố (100% DOI kiểm chứng)", "Phần 1 • Khảo sát")
add_table(
    s3, 0.4, 1.25, 12.53, 5.55,
    headers=["Công trình", "Xuất bản & DOI", "Phương pháp", "Dữ liệu", "Kết quả chính", "Hạn chế chính"],
    rows=[
        ["Xu et al. (2002)\nCryptoPAn", "IEEE ICNP 2002\n10.1109/ICNP.2002.1181415", "Mã hóa bảo toàn tiền tố theo bit", "Network / IP logs", "Ẩn danh IP giữ cấu trúc mạng", "Chỉ xử lý IP; dễ bị fingerprinting"],
        ["Varanda et al. (2021)", "JISA (Elsevier)\n10.1016/j.jisa.2021.103021", "Regex + HMAC-SHA256", "System / network logs", "Bảo toàn liên kết khi ẩn danh", "Phụ thuộc Regex, không hiểu ngữ cảnh"],
        ["Zhu et al. (2023)\nLogHub", "IEEE ISSRE 2023\n10.1109/ISSRE59848.2023.00071", "Chuẩn hóa benchmark log đa miền", "16–19 hệ thống (>77 GB)", "Chuẩn đánh giá phân tích log", "Chưa có sẵn nhãn nhạy cảm/bí mật"],
        ["Oqaily et al. (2024)\niCAT+", "IEEE TDSC 21(4)\n10.1109/TDSC.2023.3317806", "NLP dịch chính sách + ẩn danh", "Log có cấu trúc", "Linh hoạt theo yêu cầu", "Phụ thuộc schema cố định"],
        ["Aghili et al. (2025)", "ACM FSE 2025\n10.1145/3715779", "Khảo sát 25 bộ log & 45 kỹ sư", "25 bộ log & GDPR/CCPA", "Định nghĩa 9 thuộc tính nhạy cảm", "Chưa có mô hình tự động phát hiện"],
        ["Aghili et al. (2026)\nSDLog (Bài nền)", "ACM TOSEM 2026\n10.1145/3833386", "CodeBERT + Linear + CE (2 tầng)", "32.000 log (16 tập LogHub)", "0-shot 92.9% F1;\n100-shot 98.4% F1", "Mất cân bằng lớp O (~87%) yếu Recall;\nchưa có B-SECRET & pipeline JSON"],
    ],
    col_widths=[1.75, 2.35, 2.0, 1.85, 1.98, 2.6],
    font_size=9.8,
    highlight_rows={5},
)

# ==============================================================================
# SLIDE 4: 1. TỔNG HỢP CÁC BỘ DỮ LIỆU LIÊN QUAN
# ==============================================================================
s4 = prs.slides.add_slide(blank_layout)
add_header(s4, "Tổng hợp các bộ dữ liệu sử dụng trong nghiên cứu", "Phần 1 • Khảo sát dữ liệu")
add_table(
    s4, 0.5, 1.35, 12.33, 3.8,
    headers=["Bộ dữ liệu", "Nguồn gốc", "Quy mô", "Hệ nhãn", "Mục đích sử dụng trong DT071"],
    rows=[
        ["LogHub (Zhu et al., 2023)", "16 hệ thống thực (Mobile, OS, Distributed, Server...)", ">77 GB log thô", "Chưa gán nhãn PII", "Nguồn log hệ thống thực tế đa miền"],
        ["SDLog-32K (Aghili et al., 2026)", "Trích 2.000 dòng/tập từ 16 tập LogHub", "32.000 dòng log", "8 nhãn Main + 3 nhãn Net (IOB)", "Huấn luyện & đánh giá LOOCV 4 miền (Android, Mac, Spark, OpenSSH)"],
        ["DT071 Structured JSON App Logs (Nhóm xây dựng)", "Tổng hợp có kiểm soát theo log JSON thực tế (9 templates)", "1.000 log JSON\n(200/100/700)", "9 nhãn (+ B-SECRET: API key, JWT, AWS, DB pass...)", "Kiểm chứng phát hiện bí mật ứng dụng, chống che nhầm từ khóa bẫy & đo Overhead"],
    ],
    col_widths=[2.4, 2.6, 1.7, 2.3, 3.33],
    font_size=11,
    highlight_rows={2},
)
add_box(s4, 0.5, 5.35, 12.33, 1.45, "Điểm nhấn về tính bổ trợ của dữ liệu", [
    ("LogHub / SDLog-32K:", "Kiểm chứng khả năng tổng quát hóa ngoài miền (0-shot LOOCV & Few-shot) trên 4 miền hệ thống khác nhau."),
    ("DT071 JSON App Logs:", "Bổ sung khoảng trống bí mật ứng dụng (API key, JWT, AWS key, DB password) và từ khóa bẫy mà LogHub không có."),
], accent=NAVY, font_size=12.5)

# ==============================================================================
# SLIDE 5: 2. KHOẢNG TRỐNG NGHIÊN CỨU & MỤC TIÊU (NỐI 3 Ý)
# ==============================================================================
s5 = prs.slides.add_slide(blank_layout)
add_header(s5, "2. Khoảng trống nghiên cứu → Mục tiêu → Thực nghiệm chứng minh", "Phần 2 • Khoảng trống & Mục tiêu")
add_box(s5, 0.5, 1.3, 3.9, 5.45, "1. Bài gốc SDLog còn thiếu gì?", [
    ("Mất cân bằng lớp nghiêm trọng:", "~87% token là lớp O; SDLog gốc dùng 1 lớp Linear + CrossEntropy đồng đều nên dự đoán bảo thủ, Recall thấp ở miền khó (Mac, Spark)."),
    ("Thiếu bí mật ứng dụng:", "LogHub & SDLog không có lớp B-SECRET (API key, JWT, AWS key, DB password)."),
    ("Chưa có pipeline che JSON:", "Chỉ dừng ở gán nhãn NER, chưa đo tỷ lệ che nhầm (FRR) trên từ khóa bẫy và độ trễ vận hành."),
    ("Chưa có kiểm định thống kê:", "Chưa kiểm định ghép cặp (Paired Bootstrap 95% CI) khi so sánh với baseline."),
], accent=CRIMSON, font_size=12.5)

add_box(s5, 4.7, 1.3, 3.9, 5.45, "2. Mục tiêu nhóm làm thêm", [
    ("Mục tiêu 1 (Cải tiến kiến trúc):", "Đề xuất Modified SDLog = CodeBERT + Residual BiLSTM (256×2 fp32) + LayerNorm + Class-Weighted Focal Loss nhằm nâng Recall & F1 trên miền log chưa từng thấy (chỉ +2.01% params)."),
    ("Mục tiêu 2 (Ứng dụng DT071):", "Transfer Learning 8 → 9 nhãn (+ B-SECRET) và xây dựng Structured JSON Redaction Pipeline bảo toàn cấu trúc log & trường debug."),
], accent=NAVY, font_size=12.5)

add_box(s5, 8.9, 1.3, 3.93, 5.45, "3. Thực nghiệm chứng minh", [
    ("LOOCV 4 miền LogHub:", "So sánh công bằng Baseline SDLog vs Modified SDLog (cùng máy, cùng quy trình khóa Val → Test) trên Android, Mac, Spark, OpenSSH + RQ3 Few-shot."),
    ("700 unseen DT071 JSON logs:", "Đo P/R/F1, Secret Recall (99.79%), Secret Leakage (0.21%), False Redaction Rate (0.90%) và Overhead (15.92 ms/log)."),
    ("Paired Bootstrap (B = 10.000):", "Kiểm định 95% CI ghép cặp chứng minh vượt trội có ý nghĩa thống kê (p = 0.0001)."),
], accent=GREEN, font_size=12.5)

# ==============================================================================
# SLIDE 6: 2. BẢN ĐỒ TÁCH BẠCH ĐÓNG GÓP
# ==============================================================================
s6 = prs.slides.add_slide(blank_layout)
add_header(s6, "Bản đồ tách bạch: Tái lập bài gốc vs Nhóm tự phát triển", "Phần 2 • Phạm vi đóng góp")
add_table(
    s6, 0.5, 1.35, 12.33, 5.3,
    headers=["Hạng mục", "Tác giả SDLog (TOSEM 2026)", "Nhóm tái lập (có chọn lọc)", "Nhóm tự phát triển & mở rộng (DT071)"],
    rows=[
        ["Dữ liệu", "16 tập LogHub (32.000 log,\n8 nhãn Main + 3 nhãn Net)", "4 miền đại diện LogHub\n(Android, Mac, Spark, OpenSSH — 8.000 test)", "Tự sinh 1.000 log JSON ứng dụng có nhãn thứ 9 B-SECRET + từ khóa nhiễu (3 unseen templates)"],
        ["Mô hình", "CodeBERT + Linear + CE\n(2 tầng Main & Net)", "Chạy lại Baseline SDLog Main (124.06M)\n+ Regex 8 mẫu (500 hoán vị)", "Đề xuất Modified SDLog (Residual BiLSTM + Focal Loss, 126.56M, +2.01%) & Transfer 8 → 9 nhãn"],
        ["Đầu ra &\nĐo lường", "Chỉ gán nhãn token\n(Precision / Recall / F1)", "Giữ nguyên hàm đo gốc\ncompute_metrics_entity(p_match=True)", "Structured JSON Redaction Pipeline + Secret Recall, FRR, Overhead + Paired Bootstrap 95% CI"],
        ["Kết quả\ntiêu biểu", "RQ2 4 miền TB: 73.83% F1;\nOverall 16 tập: 92.9% (0-shot)", "Android RQ2: 81.90% F1 (Regex 41–42%);\nTB 4 miền cùng máy: 60.22% F1", "TB 4 miền RQ2: 70.24% (+10.02% F1, +11.30% R);\nMac 63.86% (vượt tác giả +8.46%); DT071: 98.26% F1"],
    ],
    col_widths=[1.4, 3.2, 3.2, 4.53],
    font_size=11,
    highlight_rows={3},
)

# ==============================================================================
# SLIDE 7: 3. DỮ LIỆU & PHÂN BỐ NHÃN
# ==============================================================================
s7 = prs.slides.add_slide(blank_layout)
add_header(s7, "3. Dữ liệu & Phân bố nhãn", "Phần 3 • Dữ liệu")
add_bullets(s7, 0.5, 1.3, 5.2, 5.5, [
    ("LogHub (bản gán nhãn SDLog):", "32.000 dòng từ 16 hệ thống. Nhóm đánh giá trên 4 miền đại diện: Android (257 GT, 166 templates), Mac (439 GT, 341 templates), Spark (1.557 GT, 36 templates), OpenSSH (4.968 GT, 27 templates)."),
    ("Mất cân bằng lớp mạnh:", "~87% token là lớp O (không nhạy cảm)."),
    ("DT071 Structured JSON App Logs:", "1.000 log JSON (200 Train / 100 Val / 700 Test) chứa 6 dạng bí mật (sk_live_, AKIA, eyJ, ghp_, db_password, cs_) và từ khóa bẫy (token_ttl, password_policy, key_rotation_days...)."),
    ("Phân bố ổn định giữa 3 tập DT071:", "Token nhạy cảm chiếm 29.79% (Train), 29.51% (Val), 33.05% (Test)."),
], font_size=13.5, space_after=10)
add_picture_fit(s7, os.path.join(ASSETS, "fig2_data_distribution.png"), 5.9, 1.25, 6.9, 5.5)

# ==============================================================================
# SLIDE 8: 3. TIỀN XỬ LÝ, LOẠI TRÙNG & CHỐNG RÒ RỈ DỮ LIỆU
# ==============================================================================
s8 = prs.slides.add_slide(blank_layout)
add_header(s8, "Tiền xử lý, Kiểm tra trùng lặp & Chống rò rỉ dữ liệu", "Phần 3 • Chống rò rỉ dữ liệu")
add_box(s8, 0.5, 1.3, 6.0, 2.75, "LogHub — Chia theo miền (LOOCV)", [
    ("Không trộn ngẫu nhiên theo dòng:", "Tránh lặp template giữa Train và Test."),
    ("Tách 100% miền đích làm Test:", "2.000 dòng (6.25%) hoàn toàn chưa từng thấy."),
    ("15 miền còn lại:", "Chia phân tầng theo từng tập 90% Train (27.000) / 10% Val (3.000), seed = 42."),
], accent=NAVY, font_size=12.5)

add_box(s8, 6.8, 1.3, 6.03, 2.75, "DT071 JSON Logs — Tách thực thể & Template ẩn", [
    ("Tỷ lệ 20% / 10% / 70%:", "200 Train / 100 Val / 700 Test (tập Test lớn để kiểm chứng chặt)."),
    ("Tách rời hoàn toàn từ vựng thực thể:", "users, hosts, urls, paths, services không giao nhau giữa Train/Val và Test."),
    ("3 Unseen Templates (6, 7, 8):", "Chỉ xuất hiện trong tập Test để kiểm tra tổng quát hóa ngữ cảnh mới."),
], accent=GREEN, font_size=12.5)

add_table(
    s8, 0.5, 4.3, 12.33, 2.4,
    headers=["Kiểm tra rò rỉ (data_audit_summary.json)", "Train (n=200)", "Val (n=100)", "Test (n=700)", "Kết luận"],
    rows=[
        ["Số mẫu trùng nội bộ (Internal duplicates)", "0 / 200 (0%)", "0 / 100 (0%)", "0 / 700 (0%)", "Sạch hoàn toàn"],
        ["Giao giữa các tập với Test (Train ∩ Test, Val ∩ Test)", "0 mẫu", "0 mẫu", "—", "0% rò rỉ vào Test"],
        ["Tỷ lệ token nhạy cảm / lớp O", "29.79% / 70.21%", "29.51% / 70.49%", "33.05% / 66.95%", "Phân bố đồng đều"],
    ],
    col_widths=[4.2, 2.0, 2.0, 2.0, 2.13],
    font_size=11.5,
    highlight_rows={1},
)

# ==============================================================================
# SLIDE 9: 3. KIẾN TRÚC ĐỀ XUẤT: MODIFIED SDLOG
# ==============================================================================
s9 = prs.slides.add_slide(blank_layout)
add_header(s9, "Kiến trúc đề xuất: Modified SDLog", "Phần 3 • Kiến trúc mô hình")
add_bullets(s9, 0.5, 1.3, 4.9, 5.5, [
    ("Vì sao cải tiến Tầng 1 (SDLog Main)?", "Tầng 2 (SDLog Net) đã bão hòa (IP 99.7%, Port 100%). Nút thắt nằm ở Tầng 1 khi phát hiện đa miền."),
    ("Backbone CodeBERT (768-d):", "Trích xuất biểu diễn ngữ cảnh cho cả cú pháp code và văn bản log."),
    ("Residual BiLSTM (256×2, fp32):", "Nắm bắt phụ thuộc chuỗi hai chiều dọc ranh giới IOB; chạy fp32 với pack_padded_sequence để ổn định khi train fp16."),
    ("Residual + LayerNorm:", "Chiếu 512 → 768, cộng tắt với đầu ra CodeBERT rồi chuẩn hóa trước Classifier."),
    ("Chi phí cực nhẹ:", "Chỉ tăng +2.01% tham số (124.06M → 126.56M)."),
], font_size=13.5, space_after=9)
add_picture_fit(s9, os.path.join(ASSETS, "fig3_arch_modified_sdlog.png"), 5.6, 1.25, 7.2, 5.5)

# ==============================================================================
# SLIDE 10: 3. HÀM MẤT MÁT & PIPELINE CHE BÍ MẬT JSON
# ==============================================================================
s10 = prs.slides.add_slide(blank_layout)
add_header(s10, "Hàm mất mát Class-Weighted Focal Loss & JSON Redaction Pipeline", "Phần 3 • Phương pháp")
add_box(s10, 0.5, 1.25, 12.33, 2.1, "Class-Weighted Focal Loss (xử lý mất cân bằng lớp ~87% O)", [
    ("Công thức:", "L = − α_y · (1 − p_t)^γ · log(p_t)   với γ = 1.5,   w_O = 1.0,   w_sensitive = 2.5,   w_B-SECRET = 3.0."),
    ("Cơ chế:", "Giảm trọng số các token O dễ đoán (p_t → 1), ép mô hình tập trung vào token nhạy cảm hiếm và ranh giới thực thể khó."),
    ("Transfer Learning 8 → 9 nhãn:", "Kế thừa toàn bộ trọng số CodeBERT + Residual BiLSTM từ LogHub, mở rộng đầu phân loại thêm nhãn B-SECRET."),
], accent=NAVY, font_size=12.5)
add_picture_fit(s10, os.path.join(ASSETS, "fig4_pipeline_redaction.png"), 0.5, 3.5, 12.33, 3.45)

# ==============================================================================
# SLIDE 11: 3. QUY TRÌNH KHÓA MÔ HÌNH TRÊN VALIDATION & ĐÁNH GIÁ CÔNG BẰNG
# ==============================================================================
s11 = prs.slides.add_slide(blank_layout)
add_header(s11, "Quy trình khóa mô hình trên Validation & Đánh giá công bằng", "Phần 3 • Quy trình đánh giá")
add_box(s11, 0.5, 1.35, 3.85, 3.1, "Bước 1: Huấn luyện (Train)", [
    ("Cùng hạt giống (seed = 42):", "Baseline SDLog và Modified SDLog chạy cùng tập Train/Val/Test và cùng phần cứng."),
    ("Cấu hình minh bạch:", "Mixed precision fp16, batch size 8, AdamW, lưu checkpoint theo từng epoch."),
], accent=NAVY, font_size=12.5)

add_box(s11, 4.74, 1.35, 3.85, 3.1, "Bước 2: Khóa trên Validation", [
    ("Chọn Best Checkpoint:", "Khóa hoàn toàn theo eval_loss thấp nhất trên Validation (load_best_model_at_end=True)."),
    ("Không rò rỉ Test:", "Tuyệt đối không nhìn tập Test để chỉnh siêu tham số hay hậu xử lý."),
], accent=CRIMSON, font_size=12.5)

add_box(s11, 8.98, 1.35, 3.85, 3.1, "Bước 3: Đánh giá 1 lần trên Test", [
    ("Dự đoán argmax chuẩn:", "Gán nhãn đa lớp (8–9 nhãn) trực tiếp từ xác suất đầu ra."),
    ("Kiểm định ghép cặp:", "Chạy Paired Bootstrap (B = 10.000) để xác nhận ý nghĩa thống kê 95% CI."),
], accent=GREEN, font_size=12.5)

add_box(s11, 0.5, 4.7, 12.33, 2.1, "Bộ thước đo đánh giá toàn diện", [
    ("Thước đo gốc của bài báo:", "Giữ nguyên hàm compute_metrics_entity(p_match=True) từ SDLog/utils/eval.py để tính Precision, Recall, F1."),
    ("3 thước đo bảo mật & vận hành bổ sung (DT071):", "Secret Recall (tỷ lệ bắt bí mật), False Redaction Rate — FRR (tỷ lệ che nhầm token O), và Overhead (ms/log, Peak VRAM, #Params)."),
], accent=NAVY, font_size=13)

# ==============================================================================
# SLIDE 12: 4. KẾT QUẢ RQ2 (0-SHOT LOOCV) TRÊN 4 MIỀN LOGHUB
# ==============================================================================
s12 = prs.slides.add_slide(blank_layout)
add_header(s12, "4. Kết quả RQ2 (0-shot LOOCV) trên 4 miền LogHub", "Phần 4 • Kết quả thực nghiệm")
add_table(
    s12, 0.4, 1.25, 12.53, 4.75,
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
    col_widths=[1.35, 2.35, 0.95, 1.15, 0.95, 0.95, 1.0, 1.05, 2.78],
    font_size=9.8,
    highlight_rows={1, 3, 5, 7, 9},
)
tb = s12.shapes.add_textbox(Inches(0.5), Inches(6.15), Inches(12.33), Inches(0.8))
tf = tb.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
p.text = "Ghi chú đối chiếu: Trên Android_2k, Regex 8 mẫu (500 hoán vị) chỉ đạt F1 = 41.16%–42.45% (426 FP). Modified SDLog thắng Baseline trên cả 4/4 miền hệ thống."
p.font.name = "Segoe UI"
p.font.size = Pt(11.5)
p.font.italic = True
p.font.color.rgb = SLATE

# ==============================================================================
# SLIDE 13: 4. BIỂU ĐỒ SO SÁNH 4 MIỀN LOGHUB & RQ3 FEW-SHOT
# ==============================================================================
s13 = prs.slides.add_slide(blank_layout)
add_header(s13, "Biểu đồ hiệu năng đa miền (RQ2) & Thích nghi ít mẫu (RQ3 Few-shot)", "Phần 4 • Kết quả LogHub")
add_picture_fit(s13, os.path.join(ASSETS, "fig5_rq2_4domains.png"), 0.4, 1.25, 6.15, 4.7)
add_picture_fit(s13, os.path.join(ASSETS, "fig6_rq3_fewshot.png"), 6.75, 1.25, 6.15, 4.7)
add_bullets(s13, 0.5, 6.05, 12.33, 0.95, [
    ("RQ2 (Trái):", "Modified SDLog cải thiện đồng loạt cả 4 miền (+10.02% F1 TB), đặc biệt nổi bật trên miền khó Mac (+8.05%) và Spark (+28.94%)."),
    ("RQ3 Few-shot (Phải):", "Chỉ cần 20–100 mẫu gán nhãn mục tiêu, F1 tăng vọt >90% trên Spark và OpenSSH; ghi nhận trade-off nhỏ trên Mac 100-shot."),
], font_size=12, space_after=4)

# ==============================================================================
# SLIDE 14: 4. KẾT QUẢ DT071 TRÊN 700 LOG JSON ỨNG DỤNG
# ==============================================================================
s14 = prs.slides.add_slide(blank_layout)
add_header(s14, "Kết quả DT071 trên 700 log JSON ứng dụng (Bí mật & Redaction)", "Phần 4 • Kết quả DT071")
add_table(
    s14, 0.4, 1.2, 12.53, 2.05,
    headers=["Phương pháp", "#Params", "P (%)", "R (%)", "F1 (%)", "Secret Recall", "Secret Leakage", "FRR (Che nhầm O)", "Overhead"],
    rows=[
        ["Regex Baseline", "—", "82.46", "90.15", "86.13", "100.00%", "0.00%", "9.4657% (473 FP)", "0.072 ms"],
        ["Zero-shot Modified SDLog (8 nhãn)", "126.56M", "100.00", "45.07", "62.14", "0.00%", "100.00%", "0.0000% (0 FP)", "—"],
        ["Fine-tuned DT071 Modified SDLog (9 nhãn)", "126.56M", "98.18", "98.34", "98.26", "99.79%", "0.21%", "0.9005% (45 FP)", "15.921 ms (62.8/s)"],
    ],
    col_widths=[3.1, 0.95, 0.85, 0.85, 0.85, 1.25, 1.25, 1.75, 1.68],
    font_size=10,
    highlight_rows={2},
)
add_picture_fit(s14, os.path.join(ASSETS, "fig7_dt071_results.png"), 0.5, 3.35, 12.33, 3.6)

# ==============================================================================
# SLIDE 15: 4. KIỂM ĐỊNH THỐNG KÊ: PAIRED BOOTSTRAP 95% CI
# ==============================================================================
s15 = prs.slides.add_slide(blank_layout)
add_header(s15, "Kiểm định thống kê: Paired Bootstrap 95% CI (B = 10.000)", "Phần 4 • Kiểm định thống kê")
add_table(
    s15, 0.4, 1.2, 12.53, 2.25,
    headers=["Chỉ số (Modified DT071 − Regex Baseline)", "Modified DT071", "Regex Baseline", "Chênh lệch (Δ)", "95% CI (pp)", "p-value", "Kết luận"],
    rows=[
        ["Precision", "98.18%", "82.46%", "+15.72 pp", "[+14.34, +16.98]", "0.0001", "Có ý nghĩa thống kê"],
        ["Recall", "98.34%", "90.15%", "+8.19 pp", "[+7.27, +9.09]", "0.0001", "Có ý nghĩa thống kê"],
        ["F1-Score", "98.26%", "86.13%", "+12.12 pp", "[+11.34, +12.87]", "0.0001", "Có ý nghĩa thống kê"],
        ["False Redaction Rate (FRR)", "0.9005%", "9.4657%", "−8.57 pp", "[−9.43, −7.67]", "0.0001", "Giảm che nhầm rõ rệt"],
    ],
    col_widths=[3.4, 1.45, 1.45, 1.35, 1.85, 1.0, 2.03],
    font_size=10.5,
    highlight_rows={2, 3},
)
add_picture_fit(s15, os.path.join(ASSETS, "fig8_paired_bootstrap.png"), 0.5, 3.55, 12.33, 3.4)

# ==============================================================================
# SLIDE 16: 4. PHÂN TÍCH LỖI THỰC TẾ (ERROR ANALYSIS)
# ==============================================================================
s16 = prs.slides.add_slide(blank_layout)
add_header(s16, "Phân tích lỗi thực tế (Error Analysis)", "Phần 4 • Phân tích lỗi")
add_box(s16, 0.5, 1.3, 6.0, 5.45, "Lỗi trên 700 log test DT071 (45 FP & 41 FN)", [
    ("100% lỗi FP (45/45) rơi vào đúng 1 từ khóa mới:", "Từ khóa 'x-api-key' đứng tách rời trước AKIA... trong unseen template 7 (khi train api_key=sk_live_... dính liền 1 token)."),
    ("0/45 lỗi trên từ khóa bẫy:", "Tuyệt đối không che nhầm token_ttl, password_policy, key_rotation_days, secret_scheme, cipher_suite."),
    ("Chỉ 2/941 FN trên B-SECRET (0.21% rò rỉ):", "Đều là client_secret=cs_... trong unseen template 6 (tiền tố cs_ chưa có trong tập train)."),
    ("39 FN còn lại:", "Đều là B-USER → O sau từ khóa ngữ cảnh mới 'principal <user>' (train chỉ có 'user' và 'by')."),
], accent=CRIMSON, font_size=12.5)

add_box(s16, 6.8, 1.3, 6.03, 5.45, "Phân tích hành vi trên LogHub", [
    ("Vì sao Spark Baseline tụt mạnh (19.58%)?", "Với fp16 + bs=8 và mất cân bằng lớp, Baseline bỏ sót gần hết B-ID (Recall 15.17%); Modified SDLog cứu mạnh lên 48.52% (+28.94% F1)."),
    ("Trade-off trên Mac RQ3 100-shot:", "Mac có 341 template rất đa dạng; trọng số w_sensitive=2.5 rất mạnh ở 0-shot (+8.05% F1) nhưng dễ tăng nhẹ FP khi fine-tune ít mẫu (82.15% vs 88.13%)."),
    ("Gợi ý khắc phục thực tế:", "Bổ sung vài mẫu có tiền tố cs_ và từ khóa principal/x-api-key hoặc kết hợp quy tắc kiểm tra định dạng nhẹ cho các tiền tố bí mật mới."),
], accent=NAVY, font_size=12.5)

# ==============================================================================
# SLIDE 17: 5. THẢO LUẬN & GIỚI HẠN NGHIÊN CỨU
# ==============================================================================
s17 = prs.slides.add_slide(blank_layout)
add_header(s17, "5. Thảo luận & Giới hạn nghiên cứu", "Phần 5 • Thảo luận & Giới hạn")
add_box(s17, 0.5, 1.3, 6.0, 5.45, "Thảo luận hiệu quả & Độ ổn định", [
    ("Kiến trúc nhẹ nhưng hiệu quả rõ:", "Chỉ +2.01% tham số nhưng nâng TB 4 miền LogHub thêm +10.02% F1 và +11.30% Recall."),
    ("Ý nghĩa thực tiễn của FRR thấp:", "Giảm tỷ lệ che nhầm từ 9.47% (Regex) xuống 0.90% giúp kỹ sư vẫn giữ nguyên thông tin debug mà vẫn chặn 99.79% bí mật."),
    ("Khả năng triển khai:", "Độ trễ 15.92 ms/log (62.81 logs/s trên 1 GPU), phù hợp tích hợp làm sidecar/pipeline lọc log bất đồng bộ."),
    ("Độ ổn định đã kiểm chứng:", "LOOCV 4 miền khác nhau, 500 hoán vị Regex, và Paired Bootstrap B = 10.000."),
], accent=NAVY, font_size=12.5)

add_box(s17, 6.8, 1.3, 6.03, 5.45, "Giới hạn trung thực & Hướng mở rộng", [
    ("Dữ liệu DT071 tổng hợp có kiểm soát:", "9 template JSON tuy có tách thực thể và 3 unseen templates, nhưng cần kiểm thử thêm trên log production thực tế."),
    ("Chạy 1 seed cố định (seed = 42):", "Chưa chạy lặp đa seed (3–5 seeds) để vẽ phân bố phương sai huấn luyện."),
    ("Phạm vi thực nghiệm:", "Riêng Android chưa chạy Baseline RQ3; có thể mở rộng bootstrap cho 4 tập LogHub."),
    ("Tối ưu độ trễ (Hướng phát triển):", "Thử nghiệm backbone nhẹ hơn (DistilRoBERTa / DeBERTa-v3-small) hoặc lượng tử hóa ONNX/INT8 cho hệ thống log lưu lượng cao."),
], accent=CRIMSON, font_size=12.5)

# ==============================================================================
# SLIDE 18: 6. KẾT LUẬN
# ==============================================================================
s18 = prs.slides.add_slide(blank_layout)
add_header(s18, "6. Kết luận", "Phần 6 • Kết luận")
add_box(s18, 0.5, 1.35, 12.33, 5.3, "Tổng kết đóng góp của đề tài DT071", [
    ("1. Cải tiến kiến trúc Modified SDLog:", "Kết hợp CodeBERT + Residual BiLSTM (256×2 fp32) + LayerNorm + Class-Weighted Focal Loss (+2.01% tham số), vượt Baseline SDLog trên cả 4/4 miền LogHub (+10.02% F1, +11.30% Recall; riêng Mac đạt 63.86%, vượt tác giả +8.46%)."),
    ("2. Mở rộng bảo vệ bí mật ứng dụng & JSON Redaction Pipeline:", "Xây dựng bộ 1.000 log JSON có kiểm soát (0% rò rỉ vào Test), mở rộng 8 → 9 nhãn (+ B-SECRET), đạt 98.26% F1, 99.79% Secret Recall, giảm tỷ lệ che nhầm FRR từ 9.47% xuống 0.90% với độ trễ 15.92 ms/log."),
    ("3. Quy trình đánh giá chặt chẽ & kiểm định thống kê:", "Khóa mô hình trên Validation trước khi Test, phân tích lỗi chi tiết đến từng mẫu FP/FN, và chứng minh độ vượt trội bằng Paired Bootstrap 95% CI (B = 10.000, ΔF1 = +12.12 pp, ΔFRR = −8.57 pp, p = 0.0001)."),
], accent=GREEN, font_size=14.5)

# ==============================================================================
# SLIDE 19: 7. TÀI LIỆU THAM KHẢO (100% DOI KIỂM CHỨNG)
# ==============================================================================
s19 = prs.slides.add_slide(blank_layout)
add_header(s19, "7. Tài liệu tham khảo (100% đã xuất bản — Đã kiểm chứng DOI)", "Phần 7 • Tài liệu tham khảo")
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
tb = s19.shapes.add_textbox(Inches(0.5), Inches(1.22), Inches(12.33), Inches(5.7))
tf = tb.text_frame
tf.word_wrap = True
for i, ref in enumerate(refs):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    p.text = ref
    p.font.name = "Segoe UI"
    p.font.size = Pt(11.5)
    p.font.color.rgb = SLATE
    p.space_after = Pt(6)

# ==============================================================================
# SLIDE 20: THANK YOU
# ==============================================================================
s20 = prs.slides.add_slide(blank_layout)
slide_num = 20
bg = s20.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
bg.fill.solid()
bg.fill.fore_color.rgb = NAVY
bg.line.fill.background()

tb = s20.shapes.add_textbox(Inches(1.0), Inches(2.6), Inches(11.33), Inches(1.2))
p = tb.text_frame.paragraphs[0]
p.alignment = PP_ALIGN.CENTER
p.text = "Trân trọng cảm ơn!"
p.font.name = "Segoe UI"
p.font.size = Pt(46)
p.font.bold = True
p.font.color.rgb = WHITE

tb2 = s20.shapes.add_textbox(Inches(1.0), Inches(4.0), Inches(11.33), Inches(1.2))
tf2 = tb2.text_frame
tf2.word_wrap = True
p2 = tf2.paragraphs[0]
p2.alignment = PP_ALIGN.CENTER
p2.text = "DT071 — Bảo vệ bí mật và thông tin nhạy cảm trong log ứng dụng\nMã nguồn & Dashboard trực quan: https://github.com/Duongnguyen0808/DT071"
p2.font.name = "Segoe UI"
p2.font.size = Pt(16)
p2.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

prs.save(OUT_PPTX)
print("Saved PPTX:", OUT_PPTX)
