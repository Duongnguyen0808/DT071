# Tài liệu Chuẩn bị Slide Báo cáo Cuối kỳ — DT071
**Đề tài:** Bảo vệ bí mật và thông tin nhạy cảm trong log ứng dụng  
**Bài báo nền:** Aghili et al. (2026), *SDLog: A Deep Learning Framework for Detecting Sensitive Information in Software Logs*, **ACM TOSEM**, DOI: `10.1145/3833386`.

---

## Bản đồ Tách bạch: Nhóm chạy lại phần nào vs Tự làm thêm phần nào?
*(Gợi ý đặt 1 slide tổng quan này ngay sau Mục tiêu hoặc trước Phần Kết quả để giảng viên nhìn rõ ngay ranh giới đóng góp)*

| Hạng mục | Tác giả bài báo (SDLog, TOSEM 2026) | Nhóm tái lập (có chọn lọc) | Nhóm tự phát triển & mở rộng (DT071) |
|---|---|---|---|
| **Dữ liệu** | 16 tập LogHub (32.000 log, 8 nhãn Main + 3 nhãn Net) | 4 miền đại diện LogHub (`Android`, `Mac`, `Spark`, `OpenSSH` — 8.000 log test) | Tự sinh bộ **1.000 log JSON ứng dụng** có **nhãn thứ 9 `B-SECRET`** (API key, JWT, AWS key, DB password, PAT, client secret) + từ khóa nhiễu |
| **Mô hình** | 2 tầng `CodeBERT + Linear + CrossEntropy` (`SDLog Main` & `SDLog Net`) | Chạy lại **Baseline `SDLog Main`** (`124.06M` params) + **Regex 8 mẫu (500 hoán vị)** | Đề xuất **`Modified SDLog`** (`CodeBERT + Residual BiLSTM 256×2 fp32 + LayerNorm + Class-Weighted Focal Loss`, `126.56M` params, chỉ `+2.01%`) & Transfer Learning `8 → 9` nhãn |
| **Đầu ra & Đo lường** | Chỉ phát hiện nhãn token (`P / R / F1`) | Giữ nguyên hàm đo gốc `compute_metrics_entity(p_match=True)` | Xây **Structured JSON Redaction Pipeline**, đo đủ **Secret Recall (`99.79%`)**, **False Redaction (`0.90%`)** và **Overhead (`15.92 ms/log`)** |
| **Kết quả tiêu biểu** | RQ2 4 miền TB: `73.83%` F1; Overall 16 tập: `92.9%` (0-shot) / `98.4%` (100-shot) | Android RQ2: `81.90%` F1 (vs Regex `41.16–42.45%`); TB 4 miền: `60.22%` F1 | TB 4 miền RQ2: **`70.24%`** (`+10.02%` F1, `+11.30%` Recall vs Baseline); `Mac` đạt `63.86%` (vượt tác giả `+8.46%`); DT071 đạt **`98.26%` F1** |

---

## Phần 1: Giới thiệu và Khảo sát

### 1.1. Đặt vấn đề
- Log phần mềm là nguồn dữ liệu cốt lõi để gỡ lỗi, giám sát và AIOps, nhưng thường xuyên chứa **PII** (username, IP, ID), **quasi-identifiers** (file path, cấu hình) và đặc biệt ở log ứng dụng hiện đại còn chứa **bí mật ứng dụng** (`API key`, `JWT/Bearer`, `AWS key`, `DB password`).
- Rủi ro rò rỉ dữ liệu & quy định pháp lý (GDPR, CCPA, HIPAA) khiến doanh nghiệp ngại chia sẻ log.
- Phương pháp phổ biến là viết **Regex thủ công** nhưng tốn công sức, thiếu chuẩn chung, xung đột thứ tự chạy và kém chính xác trên dữ liệu phi cấu trúc.

### 1.2. Bảng tổng hợp các công trình đã xuất bản cùng chủ đề *(100% có DOI, không trích arXiv)*

| Công trình (Năm) | Xuất bản & DOI | Phương pháp | Dữ liệu | Kết quả chính | Hạn chế chính |
|---|---|---|---|---|---|
| **Xu et al. (2002)** — *CryptoPAn* | IEEE ICNP 2002<br>`10.1109/ICNP.2002.1181415` | Mã hóa bảo toàn tiền tố (prefix-preserving) theo bit | Network traffic / IP logs | Ẩn danh hóa IP giữ cấu trúc mạng | Chỉ xử lý duy nhất địa chỉ IP; dễ bị tấn công fingerprinting/injection |
| **Varanda et al. (2021)** | J. Inf. Secur. Appl. (JISA)<br>`10.1016/j.jisa.2021.103021` | Regex + HMAC-SHA256 pseudonymization | System / network logs | Bảo toàn tính liên kết khi ẩn danh IP | Phụ thuộc Regex thủ công, không hiểu ngữ cảnh câu log |
| **Zhu et al. (2023)** — *LogHub* | IEEE ISSRE 2023<br>`10.1109/ISSRE59848.2023.00071` | Bộ benchmark log đa miền chuẩn hóa | 16–19 hệ thống thực tế (>77 GB) | Chuẩn đánh giá chung cho phân tích log | Chưa có sẵn nhãn nhạy cảm PII/bí mật ứng dụng |
| **Oqaily et al. (2024)** — *iCAT+* | IEEE TDSC 21(4)<br>`10.1109/TDSC.2023.3317806` | NLP dịch yêu cầu riêng tư + tập kỹ thuật ẩn danh | Log có cấu trúc / dữ liệu mạng | Linh hoạt theo chính sách người dùng | Phụ thuộc cấu trúc trường định sẵn, khó áp dụng cho log tự do |
| **Aghili et al. (2025)** | Proc. ACM Softw. Eng. (FSE)<br>`10.1145/3715779` | Khảo sát hệ thống + phân tích 25 bộ log + khảo sát 45 kỹ sư | 25 tập log công khai & luật GDPR/CCPA | Định nghĩa chuẩn 9 thuộc tính nhạy cảm trong log | Chưa xây dựng mô hình tự động phát hiện |
| **Aghili et al. (2026)** — *SDLog* | ACM TOSEM<br>`10.1145/3833386` | `CodeBERT + Linear + CrossEntropy` (2 tầng `Main` & `Net`) | 32.000 dòng gán nhãn từ 16 tập LogHub | 0-shot `92.9%` F1; 100-shot `98.4%` F1, `99.5%` Recall | Mất cân bằng lớp `O` (~87%) làm yếu Recall ở miền khó (`Mac`, `Spark`); **chưa có bí mật ứng dụng (`API key`, `JWT`, `DB password`)** và chưa có pipeline che JSON |

- **Hình chèn Slide Phần 1:** [fig1_survey_trend.png](sdlog_final_dt071/slide_assets/fig1_survey_trend.png)

---

## Phần 2: Khoảng trống Nghiên cứu và Mục tiêu

### 2.1. Hai khoảng trống từ nghiên cứu trước (SDLog)
1. **Hạn chế về kiến trúc & mất cân bằng lớp:** `SDLog Main` gốc chỉ gắn 1 lớp `Linear` độc lập từng token và dùng `CrossEntropyLoss` đồng đều. Khi ~87% token là lớp `O`, mô hình dự đoán bảo thủ → **Recall thấp** và dễ lệch ranh giới IOB trên hệ thống log chưa từng thấy (`Mac`, `Spark`).
2. **Hạn chế về phạm vi bảo mật ứng dụng:** Bộ LogHub và SDLog gốc **không có lớp bí mật ứng dụng** (`API key`, `JWT`, `AWS key`, `DB password`, `client_secret`) và chỉ dừng ở bước gán nhãn NER, chưa có pipeline che log JSON bảo toàn trường debug (tránh che nhầm từ khóa bẫy như `token_ttl`, `password_policy`).

### 2.2. Hai mục tiêu cụ thể của nhóm (DT071)
- **Mục tiêu 1:** Đề xuất kiến trúc **`Modified SDLog`** (`CodeBERT + Residual BiLSTM + LayerNorm + Class-Weighted Focal Loss`) nhằm cải thiện **Recall** và **F1** trên các miền log chưa từng thấy, kiểm chứng công bằng trên 4 miền LogHub (`Android`, `Mac`, `Spark`, `OpenSSH`).
- **Mục tiêu 2:** Mở rộng mô hình lên **9 nhãn (`+ B-SECRET`)** bằng Transfer Learning và xây dựng **Structured JSON Redaction Pipeline**, đánh giá đầy đủ **Recall phát hiện rò rỉ**, **tỷ lệ che nhầm (`False Redaction Rate`)** và **Overhead (`ms/log`)**.

---

## Phần 3: Kiến trúc và Phương pháp

- **Vì sao tập trung cải tiến Tầng 1 (`SDLog Main`) và không sửa Tầng 2 (`SDLog Net`)?**  
  Trong bài báo gốc, Tầng 2 (`SDLog Net`) đã đạt bão hòa (`IP 99.7%`, `Port 100%`, `Host name 99.6%`). Nút thắt nằm ở Tầng 1 (`SDLog Main`), nơi quyết định phát hiện toàn bộ thực thể nhạy cảm trên log đa miền.
- **Chi tiết cải tiến `Modified SDLog`** ([modified_model.py](sdlog_final_dt071/modified_model.py)):
  1. **Residual BiLSTM + LayerNorm:** `BiLSTM` 2 chiều (`hidden=256`, chạy `float32` với `pack_padded_sequence` để ổn định khi train `fp16`) → `Linear(512 → 768)` → cộng kết nối tắt Residual với đầu ra CodeBERT → `LayerNorm` → `Classifier`. Chỉ tăng **`+2.01%` tham số** (`124.06M → 126.56M`).
  2. **Class-Weighted Focal Loss:** $\mathcal{L} = -\alpha_y (1 - p_t)^{\gamma}\log(p_t)$ với $\gamma=1.5$, $w_O = 1.0$, $w_{\text{sensitive}} = 2.5$ (và $w_{\text{B-SECRET}} = 3.0$).
  3. **Transfer Learning `8 → 9` nhãn & Structured JSON Redaction Pipeline:** Kế thừa toàn bộ trọng số từ LogHub, mở rộng đầu phân loại thêm `B-SECRET`, che theo quy tắc giữ cấu trúc `key=<REDACTED_...>` và đồng bộ che trường `actor`/`trace_id` trong JSON.

- **Hình chèn Slide Phần 3:**
  - [fig3_arch_modified_sdlog.png](sdlog_final_dt071/slide_assets/fig3_arch_modified_sdlog.png)
  - [fig4_pipeline_redaction.png](sdlog_final_dt071/slide_assets/fig4_pipeline_redaction.png)

---

## Phần 4: Dữ liệu, Làm sạch/Loại trùng và Quy trình Đánh giá

### 4.1. Nguồn dữ liệu & Đặc điểm
1. **LogHub (bản gán nhãn từ `mooselab/SDLog`):** 16 tập × 2.000 dòng = 32.000 dòng; nhóm đánh giá chọn lọc **4 miền đại diện**: `Android` (Mobile, 257 GT, 166 templates), `Mac` (OS, 439 GT, 341 templates), `Spark` (Distributed, 1.557 GT, 36 templates), `OpenSSH` (Server, 4.968 GT, 27 templates). Mất cân bằng mạnh: ~87% token là `O`.
2. **DT071 Structured JSON App Logs** ([dt071_generate_app_logs.py](sdlog_final_dt071/dt071_generate_app_logs.py)): 1.000 log JSON có bí mật ứng dụng (`sk_live_`, `AKIA`, `eyJ`, `ghp_`, `db_password`, `cs_`) và từ khóa nhiễu (`token_ttl`, `password_policy`, `key_rotation_days`, `secret_scheme`).

### 4.2. Kiểm tra trùng lặp (Deduplication) & Chống rò rỉ dữ liệu (Data Leakage)
- **LogHub (LOOCV):** Chia **theo miền hệ thống** (không trộn ngẫu nhiên theo dòng để tránh lặp template giữa Train và Test): giữ 100% tập đích (`2.000` dòng = `6.25%`) làm **Test**; 15 tập còn lại chia `90% Train (27.000)` / `10% Val (3.000)` theo từng tập (`seed=42`).
- **DT071 JSON App Logs (`20% Train / 10% Val / 70% Test`):**
  - Tách rời hoàn toàn danh sách `users`, `hosts`, `urls`, `paths`, `services` giữa `train/val` và `test`, đồng thời bổ sung **3 template chưa từng xuất hiện (`template 6, 7, 8`)** cho tập `test`.
  - **Kết quả kiểm tra trùng lặp** ([data_audit_summary.json](sdlog_final_dt071/slide_assets/data_audit_summary.json)):
    - Trùng nội bộ: `Train = 0/200`, `Val = 0/100`, `Test = 0/700`.
    - Giao giữa các tập: **`Train ∩ Test = 0`**, **`Val ∩ Test = 0`** (chỉ có 1 mẫu healthcheck trùng giữa `Train ∩ Val`, **0% rò rỉ vào Test**).
  - Phân bố token nhạy cảm đồng đều giữa 3 tập (`Train 29.79%`, `Val 29.51%`, `Test 33.05%`; lớp `O` chiếm `66.95%–70.49%`).

### 4.3. Quy trình đánh giá & Khóa mô hình trên Validation
- **Khóa mô hình trên Validation:** Trong mọi lượt train, chọn và khóa **`best_checkpoint`** dựa hoàn toàn trên **`eval_loss` thấp nhất trên tập Validation** (`load_best_model_at_end=True`), sau đó mới đánh giá 1 lần trên tập `Test` độc lập. Với bài toán NER đa lớp (8–9 nhãn), nhãn dự đoán lấy bằng `argmax` (không tune hậu kỳ trên Test).
- **Thước đo công bằng:** Dùng đúng hàm đánh giá gốc `compute_metrics_entity(p_match=True)` từ `SDLog/utils/eval.py` và bổ sung 3 thước đo bảo mật: **Secret Recall**, **False Redaction Rate** (tỷ lệ che nhầm token `O`), và **Overhead** (`ms/log`, `Peak VRAM`, `#Params`).

- **Hình chèn Slide Phần 4:** [fig2_data_distribution.png](sdlog_final_dt071/slide_assets/fig2_data_distribution.png)

---

## Phần 5: Kết quả Thực nghiệm, Phân tích Lỗi & Giới hạn

### 5.1. Bảng kết quả RQ2 (0-shot LOOCV) — Đầy đủ `#Params`, `Val Loss`, `Test P/R/F1`, `VRAM`

| Tập dữ liệu | Mô hình | `#Params` | `Best Val Loss` | Test P (%) | Test R (%) | Test F1 (%) | Peak VRAM (MB) | ΔF1 vs Baseline máy |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `Android` | Baseline SDLog (`fp32, bs=2`) | 124.06M | 0.00242 | **91.79** | 73.93 | 81.90 | 2,413 | — |
| `Android` | **Modified SDLog** (`fp16, bs=8`) | 126.56M | 0.00258 | 74.46 | **94.16** | **83.16** | 3,415 | **`+1.26%`** |
| `Mac` | Baseline SDLog (`fp16, bs=8`) | 124.06M | 0.00257 | 51.24 | 61.28 | 55.81 | 4,305 | — |
| `Mac` | **Modified SDLog** (`fp16, bs=8`) | 126.56M | **0.00237** | **63.72** | **64.01** | **63.86** | 4,385 | **`+8.05%`** *(vượt tác giả `+8.46%`)* |
| `Spark` | Baseline SDLog (`fp16, bs=8`) | 124.06M | 0.00251 | 30.93 | 14.32 | 19.58 | 4,301 | — |
| `Spark` | **Modified SDLog** (`fp16, bs=8`) | 126.56M | 0.00279 | **90.07** | **33.20** | **48.52** | 4,395 | **`+28.94%`** |
| `OpenSSH` | Baseline SDLog (`fp16, bs=8`) | 124.06M | 0.00217 | **100.00** | 71.80 | 83.59 | 4,300 | — |
| `OpenSSH` | **Modified SDLog** (`fp16, bs=8`) | 126.56M | 0.00222 | 98.97 | **75.14** | **85.42** | 4,393 | **`+1.83%`** |
| **TB Macro 4 tập** | **Baseline SDLog (cùng máy)** | 124.06M | — | 68.49 | 55.33 | 60.22 | — | — |
| **TB Macro 4 tập** | **Modified SDLog (cùng máy)** | 126.56M | — | **81.81** | **66.63** | **70.24** | — | **`+10.02%` F1 / `+11.30%` R** |

*(Đối chiếu thêm trên `Android_2k`: Regex 8 mẫu 500 hoán vị chỉ đạt `F1 = 41.16% – 42.45%` với `426 FP`; Tác giả Bảng 5 trên `Android/Mac/Spark/OpenSSH` lần lượt là `84.9% / 55.4% / 63.2% / 91.8%`, TB Macro `73.83%`.)*

### 5.2. Bảng kết quả DT071 trên 700 log JSON ứng dụng (Bí mật & Redaction)

| Phương pháp | `#Params` | Precision (%) | Recall (%) | F1 (%) | Secret Recall (`B-SECRET`) | Secret Leakage | False Redaction (`O` bị che nhầm) | Overhead (`ms/log`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Regex Baseline** | — | 82.46 | 90.15 | 86.13 | 100.00% | 0.00% | 9.4657% (`473` FP) | 0.072 ms |
| **Zero-shot Modified SDLog (8 nhãn)** | 126.56M | 100.00 | 45.07 | 62.14 | **0.00%** | **100.00%** | 0.0000% (`0` FP) | — |
| **Fine-tuned DT071 Modified SDLog (9 nhãn)** | 126.56M | **98.18** | **98.34** | **98.26** | **99.79%** | **0.21%** | **0.9005%** (`45` FP) | **15.921 ms** (`62.81 logs/s`) |

- **Hình chèn Slide Phần 5:**
  - [fig5_rq2_4domains.png](sdlog_final_dt071/slide_assets/fig5_rq2_4domains.png)
  - [fig6_rq3_fewshot.png](sdlog_final_dt071/slide_assets/fig6_rq3_fewshot.png)
  - [fig7_dt071_results.png](sdlog_final_dt071/slide_assets/fig7_dt071_results.png)

### 5.3. Phân tích lỗi thực tế (Error Analysis)
1. **Trên DT071 (`45 FP` và `41 FN` trong 700 log test — trích từ `redacted_test_logs.jsonl`):**
   - **Toàn bộ `45/45 FP` (100%)** chỉ rơi vào 1 từ khóa mới là **`x-api-key`** (trong template ẩn 7: `... x-api-key AKIA...`). **0/45 lỗi** rơi vào các từ khóa bẫy (`token_ttl`, `password_policy`, `key_rotation_days`, `secret_scheme`, `cipher_suite`). Nguyên nhân: khi train, `api_key=sk_live_...` nằm chung 1 token, nên mô hình nhầm `x-api-key` đứng tách rời là một phần của secret.
   - **Chỉ `2/941 FN` trên `B-SECRET` (`0.21%` rò rỉ):** cả 2 đều là `client_secret=cs_...` trong template ẩn 6 (tiền tố `cs_` chưa từng xuất hiện trong tập train).
   - **`39 FN` còn lại** đều là `B-USER → O` trong template ẩn 6 sau từ khóa ngữ cảnh mới `principal <user>` (tập train chỉ có `user <user>` và `by <user>`).
2. **Trên LogHub:**
   - **Trade-off trên `Mac` RQ3 100-shot:** `Modified SDLog` (`82.15%`) thấp hơn `Baseline` (`88.13%`) vì `Mac` có 341 template rất đa dạng; trọng số `w_sensitive=2.5` giúp mạnh ở 0-shot (`+8.05%`) nhưng dễ gây FP khi fine-tune ít mẫu.
   - **Baseline `Spark` local (`19.58%`):** nhược điểm của `fp16, bs=8` kết hợp mất cân bằng lớp khiến `Baseline` bỏ sót gần hết `B-ID` (Recall `15.17%`), trong khi `Modified SDLog` cứu mạnh lên `48.52%` (`+28.94%` F1).

### 5.4. Kiểm định Thống kê (Paired Bootstrap 95% CI), Độ ổn định & Giới hạn
- **Kiểm định ghép cặp Paired Bootstrap (`B = 10.000`, `seed = 42`, trên `700` log test DT071)** ([paired_bootstrap_dt071.json](sdlog_final_dt071/slide_assets/paired_bootstrap_dt071.json)):
  - **Δ Precision**: **`+15.72` pp** — 95% CI `[+14.34, +16.98]` (`p = 0.0001 < 0.001`)
  - **Δ Recall**: **`+8.19` pp** — 95% CI `[+7.27, +9.09]` (`p = 0.0001 < 0.001`)
  - **Δ F1-Score**: **`+12.12` pp** — 95% CI `[+11.34, +12.87]` (`p = 0.0001 < 0.001`)
  - **Δ False Redaction Rate**: **`-8.57` pp** — 95% CI `[-9.43, -7.67]` (`p = 0.0001 < 0.001`)
  - Toàn bộ khoảng tin cậy 95% đều tách biệt xa mốc `0`, khẳng định mức cải thiện của `Fine-tuned DT071 Modified SDLog` so với `Regex Baseline` có ý nghĩa thống kê chặt chẽ.
  - **Hình chèn Slide Kiểm định:** [fig8_paired_bootstrap.png](sdlog_final_dt071/slide_assets/fig8_paired_bootstrap.png)
- **Độ ổn định đã kiểm chứng:** LOOCV trên **4 miền hệ thống khác nhau** (Mobile, OS, Distributed, Server) và **500 hoán vị** cho Regex baseline.
- **Giới hạn trung thực & Hướng mở rộng:**
  1. Dữ liệu DT071 là dữ liệu tổng hợp có kiểm soát (9 template), chưa kiểm thử trên log production thực của doanh nghiệp.
  2. Các lượt train hiện chạy trên 1 seed cố định (`seed=42`); riêng `Android` chưa chạy `Baseline` RQ3 và có thể mở rộng thêm kiểm định bootstrap cho 4 tập LogHub hoặc so sánh thêm backbone nhẹ (`DistilRoBERTa` / `DeBERTa-v3-small`) để tối ưu độ trễ.

---

## Phần 6: Tài liệu Tham khảo *(100% đã xuất bản — Đã kiểm tra DOI, KHÔNG trích arXiv)*

1. R. Aghili, Q. Qin, X. Wu, T.-H. Li, F. Khomh, and H. Li (2026). *SDLog: A Deep Learning Framework for Detecting Sensitive Information in Software Logs*. **ACM Transactions on Software Engineering and Methodology (TOSEM)**. DOI: `https://doi.org/10.1145/3833386`
2. R. Aghili, H. Li, and F. Khomh (2025). *Protecting Privacy in Software Logs: What Should Be Anonymized?* **Proceedings of the ACM on Software Engineering (FSE 2025)**. DOI: `https://doi.org/10.1145/3715779`
3. J. Zhu, S. He, P. He, J. Liu, and M. R. Lyu (2023). *Loghub: A Large Collection of System Log Datasets for AI-Driven Log Analytics*. **IEEE 34th International Symposium on Software Reliability Engineering (ISSRE)**, pp. 355–366. DOI: `https://doi.org/10.1109/ISSRE59848.2023.00071`
4. Z. Feng, D. Guo, D. Tang, N. Duan, X. Feng, M. Gong, L. Shou, B. Qin, T. Liu, D. Jiang, and M. Zhou (2020). *CodeBERT: A Pre-Trained Model for Programming and Natural Languages*. **Findings of EMNLP 2020**, pp. 1536–1547. DOI: `https://doi.org/10.18653/v1/2020.findings-emnlp.139`
5. T.-Y. Lin, P. Goyal, R. Girshick, K. He, and P. Dollár (2017). *Focal Loss for Dense Object Detection*. **IEEE International Conference on Computer Vision (ICCV)**, pp. 2999–3007. DOI: `https://doi.org/10.1109/ICCV.2017.324`
6. G. Lample, M. Ballesteros, S. Subramanian, K. Kawakami, and C. Dyer (2016). *Neural Architectures for Named Entity Recognition*. **NAACL-HLT 2016**, pp. 260–270. DOI: `https://doi.org/10.18653/v1/N16-1030`
7. M. Oqaily, M. E. Kabir, S. Majumdar, Y. Jarraya, M. Zhang, M. Pourzandi, L. Wang, and M. Debbabi (2024). *iCAT+: An Interactive Customizable Anonymization Tool Using Automated Translation Through Deep Learning*. **IEEE Transactions on Dependable and Secure Computing (TDSC)**, 21(4), pp. 2799–2817. DOI: `https://doi.org/10.1109/TDSC.2023.3317806`
8. A. Varanda, L. Santos, R. L. de C. Costa, A. Oliveira, and C. Rabadão (2021). *Log Pseudonymization: Privacy Maintenance in Practice*. **Journal of Information Security and Applications**, Vol. 63, 103021. DOI: `https://doi.org/10.1016/j.jisa.2021.103021`
9. J. Xu, J. Fan, M. H. Ammar, and S. B. Moon (2002). *Prefix-Preserving IP Address Anonymization: Measurement-Based Security Evaluation and a New Cryptography-Based Scheme*. **10th IEEE International Conference on Network Protocols (ICNP)**, pp. 280–289. DOI: `https://doi.org/10.1109/ICNP.2002.1181415`
10. T. Wolf et al. (2020). *Transformers: State-of-the-Art Natural Language Processing*. **EMNLP 2020: System Demonstrations**, pp. 38–45. DOI: `https://doi.org/10.18653/v1/2020.emnlp-demos.6`
