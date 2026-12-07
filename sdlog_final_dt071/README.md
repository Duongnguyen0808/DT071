# DT071 Cuối kỳ — Cải tiến SDLog (`Modified Model + Fine-tuning + Multi-Dataset Benchmark + JSON Redaction Pipeline`)

Thư mục này chứa toàn bộ mã nguồn mở rộng, bộ sinh dữ liệu log JSON ứng dụng có secret, kết quả benchmark đa dataset và pipeline che dữ liệu nhạy cảm cho đề tài **DT071: Bảo vệ bí mật và thông tin nhạy cảm trong log ứng dụng**.

## 1. Kiến trúc & Cải tiến đề xuất (`Modified SDLog`)

- File định nghĩa model: [modified_model.py](modified_model.py) (`SDLogModifiedConfig`, `SDLogModifiedForTokenClassification`).
- Thay đổi so với SDLog gốc (`microsoft/codebert-base` + `Linear` + `CrossEntropyLoss`):
  1. **Kiến trúc đầu ra Residual BiLSTM + LayerNorm**: đặt một tầng `BiLSTM` (`hidden=256`, 2 chiều) kèm `pack_padded_sequence` (chạy ở `float32` để ổn định số học khi train `fp16`), cộng kết nối tắt (`Residual`) với biểu diễn đầu ra của CodeBERT và chuẩn hóa `LayerNorm` trước tầng `classifier`, giúp mô hình nắm bắt ranh giới tuần tự giữa các token liên tiếp trong câu log.
  2. **Hàm mất mát Class-Weighted Focal Loss** (`focal_gamma=1.5`, `w_sensitive=2.5`, `w_O=1.0`): giảm ảnh hưởng áp đảo của lớp đa số `O` và tập trung phạt vào các token biên khó phân loại, giải quyết triệt để hiện tượng Recall thấp khi suy luận sang tập log hệ thống chưa từng thấy.

## 2. Cấu trúc thư mục & File kết quả chính

- **Báo cáo 4 bảng tổng hợp**: [final_comparison_report.md](final_comparison_report.md)
- **Bảng số liệu CSV đầy đủ**: [final_benchmark_summary.csv](final_benchmark_summary.csv)
- **Script benchmark đa dataset (RQ2 + RQ3)**: [run_multidataset_benchmark.py](run_multidataset_benchmark.py) và điều phối [run_all_targets.py](run_all_targets.py)
- **Thư viện chia dữ liệu & hàm đánh giá chuẩn `SDLog/utils/eval.py`**: [common_eval.py](common_eval.py)
- **Kết quả chi tiết từng dataset (`Android`, `Mac`, `Spark`, `OpenSSH`)**: thư mục [runs](runs) (`runs/<Target>_<baseline|modified>/results.json`)
- **Mở rộng DT071 (API key, JWT, DB password & Structured JSON Redaction)**:
  - Bộ sinh dữ liệu JSON app log (`train=200`, `val=100`, `test=700` có template ẩn và token gây nhiễu): [dt071_generate_app_logs.py](dt071_generate_app_logs.py) → [dt071_app_data](dt071_app_data)
  - Script đánh giá 3 phương pháp (`Regex` vs `Zero-shot` vs `Fine-tuned 9 nhãn`) & pipeline redaction: [dt071_secret_experiment.py](dt071_secret_experiment.py)
  - Kết quả đo đạc & file JSON đã che mẫu: [dt071_results/dt071_results.json](dt071_results/dt071_results.json) và [dt071_results/redacted_test_logs.jsonl](dt071_results/redacted_test_logs.jsonl)

## 3. Lệnh chạy lại toàn bộ thực nghiệm

```powershell
# Sử dụng môi trường .venv_sdlog đã cài sẵn torch 2.7 cu126, transformers 4.51.3, seqeval 1.2.2
# (Nếu thư mục SDLog nằm ở vị trí khác './SDLog', đặt thêm: $env:SDLOG_REPO_ROOT="đường_dẫn_tới_SDLog")
$PY = ".\.venv_sdlog\Scripts\python.exe"

# 1. Chạy Modified SDLog + RQ3 trên tập Android
& $PY -u .\sdlog_final_dt071\run_multidataset_benchmark.py --target Android --model-type modified --run-rq3

# 2. Chạy nối tiếp đa dataset (Mac, Spark, OpenSSH - cả Modified, Baseline và RQ3)
& $PY -u .\sdlog_final_dt071\run_all_targets.py

# 3. Sinh bộ log JSON ứng dụng có API key/JWT/password & chạy pipeline DT071
& $PY .\sdlog_final_dt071\dt071_generate_app_logs.py
& $PY -u .\sdlog_final_dt071\dt071_secret_experiment.py --source-modified-dir .\sdlog_final_dt071\runs\Android_modified\best_model
```

## 4. Tóm tắt kết quả nổi bật

- Trên **4 tập LogHub đa miền** (`Android`, `Mac`, `Spark`, `OpenSSH`), **Modified SDLog** đạt Macro-F1 **70.24%** so với **60.22%** của Baseline (`+10.02` điểm phần trăm F1, `+11.30` điểm phần trăm Recall), thắng ở cả 4/4 dataset ở giai đoạn zero-shot cross-domain.
- Khi kết hợp **Fine-tuning RQ3** (`50–100` log tập đích), F1 đạt **96.71%** (`Android`), **99.33%** (`Spark` 50-shot / `98.11%` 100-shot), **98.96%** (`OpenSSH`), và **82.15%** (`Mac`).
- Trên **700 log JSON ứng dụng DT071** chứa `API key`, `JWT`, `AWS key`, `DB password` và từ khóa bẫy, bản fine-tune 9 nhãn đạt **F1 = 98.26%**, **Secret Recall = 99.79%**, **False Redaction Rate = 0.9005%** (giảm hơn 10 lần so với Regex `9.4657%`), và tốc độ xử lý **15.921 ms/log** (`62.81 logs/s`).
