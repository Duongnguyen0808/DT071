# Kết quả Tái lập SDLog RQ2 trên Android_2k (DT071)

Tài liệu này trình bày đầy đủ 3 bảng đối chiếu theo kết quả thực nghiệm thật từ [android_eval_results.json](android_eval_results.json), [regex_android_results.json](regex_android_results.json), [run_config.json](run_config.json) và bản bài báo [SDLog_2505.14976v1.pdf](../SDLog_2505.14976v1.pdf).

---

## Bảng 1: Số liệu tác giả công bố trong bài báo (Aghili et al., *ACM TOSEM* 2026, DOI: `10.1145/3833386`)

### 1A. SDLog Main — Bảng 5 (Leave-One-Out Cross-Validation)

| Mô hình / Phạm vi | Tập kiểm thử | Precision (%) | Recall (%) | F1 (%) | Support | Nguồn trong bài báo |
|---|---|---:|---:|---:|---:|---|
| **SDLog Main (`microsoft/codebert-base`)** | **Android (LOOCV unseen)** | **80.5** | **89.9** | **84.9** | **313** | Bảng 5, hàng `Android` |
| SDLog Main (`microsoft/codebert-base`) | Overall (gộp cả 16 tập) | 94.6 | 91.2 | 92.9 | 30873 | Bảng 5, hàng `Overall` |

> Lưu ý: Bảng 5 trong bài báo không tách riêng TP/FP/FN cho từng tập, và Bảng 5 chỉ dùng `SDLog Main` (không dùng `SDLog Net`, vì `SDLog Net` phục vụ phân lớp con `IP / Port / Host name` ở Bảng 7).

### 1B. Baseline Regex của tác giả — Bảng 4 (500 hoán vị ngẫu nhiên, toàn benchmark 16 tập)

> Giữ nguyên phạm vi Bảng 4 là **theo từng loại thuộc tính trên toàn bộ 32.000 dòng (16 tập)**, không phải số riêng cho Android.

| Thuộc tính | Best Regex Pattern (Bảng 4) | Precision Min–Max (%) | Recall Min–Max (%) | F1 Min–Max (%) |
|---|---|---:|---:|---:|
| IP | `(\b\d{1,3}(?:\.\d{1,3}){3}\b)` | 92.1 – 93.0 | 85.1 – 85.1 | 88.5 – 88.9 |
| MAC | `\b([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})\b` | 98.6 – 98.6 | 100.0 – 100.0 | 99.3 – 99.3 |
| File path | `(/\|)(([\w.-]+\|\<\*\>)/)+([\w.-]+\|\<\*\>)` | 66.6 – 68.4 | 97.7 – 98.0 | 79.3 – 80.5 |
| ID | `[uU]id[:\|-\|=\|\s/]*(\d+)` | 99.8 – 99.8 | 23.5 – 23.5 | 38.0 – 38.0 |
| URL | `[A-Za-z\.]+://[A-Za-z0-9\.\/\+#@:_\-]+(?<![:\.])` | 70.6 – 94.6 | 9.4 – 99.2 | 16.6 – 95.1 |
| Username | `r?[uU]ser[:\|-\|=\|\s/]*<(\w+)>\|r?[uU]ser[:\|-\|=\|\s/]*(\w+)` | 36.6 – 36.6 | 72.0 – 72.0 | 48.5 – 48.5 |
| Port | `[pP]ort[=: \|:\|=\|: \|\s/]*(\d{1,5})` | 96.0 – 96.2 | 8.1 – 8.1 | 15.0 – 15.0 |
| Configuration | `size\s+(\d+)` | 19.2 – 19.2 | 14.2 – 14.2 | 16.3 – 16.3 |

---

## Bảng 2: Số liệu chạy thực nghiệm trên máy của bạn (`Android_2k` — 2.000 dòng log, 257 thực thể nhạy cảm)

| Mô hình / Thí nghiệm (trên máy bạn) | Quy tắc đánh giá | Precision (%) | Recall (%) | F1 (%) | TP | FP | FN | Support |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **SDLog Main RQ2 LOOCV** (`checkpoint-25500`, `val_loss=0.002421`) | `utils/eval.py` (`p_match=True`) | **91.79** | **73.93** | **81.90** | **190** | **17** | **67** | **274** |
| — Chi tiết lớp `ID` (`250` thực thể GT) | Per-attribute (`eval.py`) | 91.50 | 73.20 | 81.33 | 183 | — | 67 | 250 |
| — Chi tiết lớp `PATH` (`7` thực thể GT) | Per-attribute (`eval.py`) | 100.00 | 100.00 | 100.00 | 7 | 0 | 0 | 7 |
| **Regex Baseline (Android do nhóm chạy, Min)** | 500 hoán vị, quy tắc `eval.py` | 29.35 | 68.87 | 41.16 | 177 | 426 | 80 | 683 |
| **Regex Baseline (Android do nhóm chạy, Mean)** | 500 hoán vị, quy tắc `eval.py` | 29.78 | 70.29 | 41.83 | — | — | — | 683 |
| **Regex Baseline (Android do nhóm chạy, Max)** | 500 hoán vị, quy tắc `eval.py` | 30.16 | 71.60 | 42.45 | 184 | 426 | 73 | 683 |
| **Regex Baseline (Android do nhóm chạy, Nhị phân)** | Chồng lấn nhị phân (không xét nhãn loại) | 30.16 | 71.60 | 42.45 | 184 | 426 | 73 | 683 |

> Ghi chú:
> - Trên `Android_2k` không có token `I-*` nên kết quả `p_match=True` và `p_match=False` trùng khớp hoàn toàn (`91.79% / 73.93% / 81.90%`).
> - Ở baseline regex trên `Android_2k`, `Username` tạo `271 FP` (bắt nhầm `userId=0`), `File path` tạo `111 FP` (bắt nhầm tên thành phần Android như `com.android.packageinstaller/.PackageInstallerActivity`), `ID` bỏ sót `73` thực thể (như `pid=...`), còn thứ tự `URL` trước `File path` làm `7` đường dẫn `dat=file:///...` bị gán nhầm thành `$URL`.

---

## Bảng 3: Bảng so sánh trực tiếp giữa kết quả của bạn và tác giả (trên tập `Android_2k`)

| Đối tượng so sánh | Precision (%) | Recall (%) | F1 (%) | TP / FP / FN | Support | Chênh lệch (điểm phần trăm) |
|---|---:|---:|---:|---|---:|---|
| **SDLog RQ2 Android — Tác giả (Bảng 5)** | **80.50** | **89.90** | **84.90** | — *(257 GT)* | 313 | Mốc đối chiếu bài báo |
| **SDLog RQ2 Android — Máy bạn** | **91.79** | **73.93** | **81.90** | `190 / 17 / 67` | 274 | **ΔP = +11.29**, **ΔR = -15.97**, **ΔF1 = -3.00** |
| **Regex Baseline Android — Máy bạn (`eval.py` Min–Max)** | 29.35 – 30.16 | 68.87 – 71.60 | 41.16 – 42.45 | `177–184 / 426 / 73–80` | 683 | SDLog máy bạn hơn Regex máy bạn: **+61.63–62.44 P**, **+2.33–5.06 R**, **+39.45–40.74 F1** |
