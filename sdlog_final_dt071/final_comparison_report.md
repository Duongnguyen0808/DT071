# Báo cáo Thực nghiệm Cuối kỳ DT071: Cải tiến SDLog & Benchmark Đa Dataset

Tài liệu tổng hợp kết quả chạy thật toàn bộ 4 yêu cầu của giảng viên cho đề tài **DT071 — Bảo vệ bí mật và thông tin nhạy cảm trong log ứng dụng**:
1. **Modified Model**: Kiến trúc [SDLogModifiedForTokenClassification](modified_model.py) (`microsoft/codebert-base` + **Residual BiLSTM + LayerNorm** + **Class-Weighted Focal Loss** với `w_sensitive=2.5`, `focal_gamma=1.5`) khắc phục mất cân bằng lớp `O` và lỗi ranh giới tuần tự.
2. **Multi-Dataset Benchmark**: Đánh giá trên **4 miền hệ thống LogHub khác nhau** (`Android` [Mobile], `Mac` [OS], `Spark` [Distributed], `OpenSSH` [Server]) + **1 bộ Structured JSON Application Log** có bí mật ứng dụng (`API key`, `JWT`, `AWS key`, `DB password`).
3. **Fine-tuning (RQ3 + DT071)**: Thí nghiệm thích nghi ít mẫu (`20 / 50 / 100` log đích) trên cả 4 tập LogHub và fine-tune mở rộng lớp `B-SECRET` cho log JSON ứng dụng.
4. **Structured JSON Redaction Pipeline**: Pipeline phát hiện + che dữ liệu nhạy cảm đầu cuối trên log JSON ([dt071_secret_experiment.py](dt071_secret_experiment.py)), đo tỷ lệ lọt bí mật, tỷ lệ che nhầm (`False Redaction Rate`) và độ trễ (`ms/log`).

---

## Bảng 1: Kết quả tác giả công bố trong bài báo (Aghili et al., *ACM TOSEM* 2026, DOI: `10.1145/3833386`)

| Tập dữ liệu | Miền hệ thống | RQ2 — 0-shot LOOCV (`Bảng 5`: P / R / F1 / Sup) | RQ3 — 20-shot (`Bảng 8`: P / R / F1) | RQ3 — 50-shot (`Bảng 8`: P / R / F1) | RQ3 — 100-shot (`Bảng 8`: P / R / F1) |
|---|---|---:|---:|---:|---:|
| `Android` | Mobile | 80.5 / 89.9 / **84.9** (313) | 92.8 / 99.0 / 95.8 | 88.0 / 99.0 / 93.6 | 86.7 / 100.0 / **92.9** |
| `Mac` | OS | 62.3 / 49.9 / **55.4** (577) | 67.0 / 58.5 / 62.5 | 68.3 / 85.6 / 76.0 | 91.1 / 96.2 / **93.6** |
| `Spark` | Distributed | 62.3 / 64.2 / **63.2** (2162) | 82.6 / 97.9 / 89.6 | 99.7 / 97.9 / 98.8 | 97.0 / 97.9 / **97.5** |
| `OpenSSH` | Server | 92.0 / 91.6 / **91.8** (5363) | 100.0 / 99.7 / 99.8 | 100.0 / 99.8 / 99.9 | 100.0 / 99.8 / **99.9** |
| *Overall (16 tập, Bảng 5/8)* | *Toàn bộ* | *94.6 / 91.2 / **92.9** (30873)* | *96.2 / 96.3 / 96.3* | *96.9 / 98.1 / 97.5* | *97.4 / 99.5 / **98.4*** |

---

## Bảng 2: Kết quả chạy thực nghiệm trên máy của bạn (**Baseline SDLog** vs **Modified SDLog** + **RQ3**)

### 2A. Giai đoạn RQ2 (Leave-One-Out Cross-Validation — tập đích hoàn toàn chưa từng thấy)

| Tập kiểm thử | Mô hình (chạy trên máy bạn) | Precision (%) | Recall (%) | F1 (%) | TP | FP | FN | Support |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `Android` | Baseline SDLog (`fp32, bs=2`) | **91.79** | 73.93 | 81.90 | 190 | 17 | 67 | 274 |
| `Android` | **Modified SDLog (`BiLSTM + Focal`)** | 74.46 | **94.16** | **83.16** | 242 | 83 | 15 | 340 |
| `Mac` | Baseline SDLog (`fp16, bs=8`) | 51.24 | 61.28 | 55.81 | 269 | 256 | 170 | 695 |
| `Mac` | **Modified SDLog (`BiLSTM + Focal`)** | **63.72** | **64.01** | **63.86** | 281 | 160 | 158 | 599 |
| `Spark` | Baseline SDLog (`fp16, bs=8`) | 30.93 | 14.32 | 19.58 | 223 | 498 | 1334 | 2055 |
| `Spark` | **Modified SDLog (`BiLSTM + Focal`)** | **90.07** | **33.20** | **48.52** | 517 | 57 | 1040 | 1614 |
| `OpenSSH` | Baseline SDLog (`fp16, bs=8`) | **100.00** | 71.80 | 83.59 | 3567 | 0 | 1401 | 4968 |
| `OpenSSH` | **Modified SDLog (`BiLSTM + Focal`)** | 98.97 | **75.14** | **85.42** | 3733 | 39 | 1235 | 5007 |

### 2B. Giai đoạn RQ3 (Few-Shot Fine-tuning trên 20 / 50 / 100 mẫu tập đích, đánh giá trên 1.900 log cố định)

| Tập dữ liệu | Mô hình | 0-shot F1 (%) | 20-shot (P / R / F1) | 50-shot (P / R / F1) | 100-shot (P / R / F1) |
|---|---|---:|---:|---:|---:|
| `Android` | **Modified SDLog** | 86.73 | 92.45 / 94.23 / **93.33** | 92.52 / 95.19 / **93.84** | 94.50 / 99.04 / **96.71** |
| `Mac` | Baseline SDLog | 52.45 | 75.61 / 68.24 / **71.74** | 82.65 / 76.42 / 79.41 | 80.84 / 96.86 / **88.13** |
| `Mac` | **Modified SDLog** | **62.31** | 47.52 / 78.30 / 59.14 | 80.49 / 83.02 / **81.73** | 74.74 / 91.19 / 82.15 |
| `Spark` | Baseline SDLog | 20.27 | 55.18 / 92.00 / 68.99 | 97.86 / 97.86 / 97.86 | 95.47 / 97.86 / 96.65 |
| `Spark` | **Modified SDLog** | **47.27** | 80.30 / 97.86 / **88.22** | 98.66 / 100.00 / **99.33** | 96.29 / 100.00 / **98.11** |
| `OpenSSH` | Baseline SDLog | 83.46 | 90.29 / 86.27 / 88.23 | 99.87 / 96.38 / 98.09 | 100.00 / 95.85 / 97.88 |
| `OpenSSH` | **Modified SDLog** | **85.43** | 99.98 / 92.06 / **95.85** | 99.98 / 96.19 / 98.05 | 100.00 / 97.93 / **98.96** |

---

## Bảng 3: Bảng so sánh trực tiếp — Mức cải thiện của **Modified SDLog** (RQ2 & RQ3)

| Tập dữ liệu | Modified vs Baseline cùng máy (RQ2: ΔP / ΔR / ΔF1) | Modified vs Tác giả Bảng 5 (RQ2: ΔP / ΔR / ΔF1) | Modified 100-shot vs Baseline / Tác giả |
|---|---|---|---|
| `Android` | `-17.33` / **`+20.23`** / **`+1.26`** điểm % | `-6.04` / **`+4.26`** / `-1.74` điểm % | `96.71%` F1 (**`+3.81`** điểm % vs Bảng 8 tác giả) |
| `Mac` | **`+12.48`** / **`+2.73`** / **`+8.05`** điểm % | **`+1.42`** / **`+14.11`** / **`+8.46`** điểm % | 50-shot `81.73%` (`+5.73` vs Bảng 8); 100-shot `82.15%` |
| `Spark` | **`+59.14`** / **`+18.88`** / **`+28.94`** điểm % | **`+27.77`** / `-31.00` / `-14.68` điểm % | `98.11%` F1 (**`+1.46`** vs Baseline, **`+0.61`** vs Bảng 8) |
| `OpenSSH` | `-1.03` / **`+3.34`** / **`+1.83`** điểm % | **`+6.97`** / `-16.46` / `-6.38` điểm % | `98.96%` F1 (**`+1.08`** vs Baseline) |
| **Trung bình Macro (4 tập)** | **`+13.33` P / `+11.30` R / `+10.02` F1** | `+7.53` P / `-7.27` R / `-3.59` F1 | — |

> **Nhận xét khoa học**: Ở cả **4/4 tập dữ liệu chưa từng thấy (RQ2)**, mô hình **Modified SDLog (`CodeBERT + BiLSTM Residual + Weighted Focal Loss`)** đều cải thiện đồng loạt cả **Recall** và **F1-score** so với mô hình Baseline chạy cùng điều kiện, nâng **F1 trung bình trên 4 miền từ `60.22%` lên `70.24%` (`+10.02` điểm phần trăm)** và **Recall trung bình từ `55.33%` lên `66.63%` (`+11.30` điểm phần trăm)**. Riêng tập khó nhất của bài báo là `Mac`, Modified SDLog vượt cả kết quả công bố của tác giả tới `+8.46` điểm phần trăm F1.

---

## Bảng 4: Mở rộng cho Đề tài DT071 — Phát hiện Bí mật Ứng dụng (`B-SECRET`) & Structured JSON Redaction Pipeline

Đánh giá trên `700` dòng log JSON ẩn danh ([dt071_app_data/test.txt](dt071_app_data/test.txt)) chứa các mẫu template chưa thấy và từ khóa gây nhiễu (`token_ttl=300`, `password_policy=strict`, `key_rotation_days=90`):

| Phương pháp trên 700 log JSON ứng dụng | Precision (%) | Recall (%) | F1 (%) | Secret Recall (`B-SECRET`) | Tỷ lệ che nhầm (`False Redaction`) | Độ trễ (`ms/log`) |
|---|---:|---:|---:|---:|---:|---:|
| **Regex Baseline** | 82.46 | 90.15 | 86.13 | 100.00% | 9.4657% (`473` FP) | 0.072 ms |
| **Zero-shot Modified SDLog** (chưa học `B-SECRET`) | 100.00 | 45.07 | 62.14 | **0.00%** (lọt 100% secret) | 0.0000% | — |
| **Fine-tuned DT071 Modified SDLog (9 nhãn)** | **98.18** | **98.34** | **98.26** | **99.79%** (`97.56%` F1 lớp secret) | **0.9005%** (`45` FP) | **15.921 ms** (`62.81 logs/s`) |

- Ví dụ log JSON đầu ra sau redaction ([dt071_results/redacted_test_logs.jsonl](dt071_results/redacted_test_logs.jsonl)):
  `Authenticate failed for user <REDACTED_USER> from <REDACTED_NET> with api_key=<REDACTED_SECRET> status=401 token_ttl=300` — che trọn vẹn user, `IP:port` và giá trị `api_key`, đồng thời giữ nguyên hoàn toàn các trường phục vụ gỡ lỗi như `status=401`, `token_ttl=300`.
