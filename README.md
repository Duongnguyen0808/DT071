# DT071

Đề tài **DT071: Bảo vệ bí mật và thông tin nhạy cảm trong log ứng dụng** — Tái lập thí nghiệm **SDLog** (Aghili et al., *ACM TOSEM* 2026, DOI: `10.1145/3833386`) và phát triển mở rộng cho bài toán bảo vệ bí mật ứng dụng cuối kỳ.

## Cấu trúc chính

- [sdlog_rq2_android/](sdlog_rq2_android/README.md): Tái lập trung thực thí nghiệm **SDLog RQ2** trên tập `Android_2k` (`microsoft/codebert-base`, LOOCV), kèm baseline 8 regex từ Bảng 4 (`500` hoán vị) và 3 bảng đối chiếu với Bảng 5 bài báo.
- [sdlog_final_dt071/](sdlog_final_dt071/README.md): Phần phát triển & mở rộng cuối kỳ gồm:
  - **Modified SDLog** (`CodeBERT + Residual BiLSTM + Class-Weighted Focal Loss`) trong [modified_model.py](sdlog_final_dt071/modified_model.py).
  - **Multi-dataset Benchmark** trên 4 miền LogHub (`Android`, `Mac`, `Spark`, `OpenSSH`) cho cả RQ2 (0-shot unseen) và RQ3 (`20 / 50 / 100-shot` fine-tuning).
  - **DT071 Application Secrets & Structured JSON Redaction Pipeline** (`B-SECRET`: API key, JWT/Bearer, AWS key, DB password) trong [dt071_generate_app_logs.py](sdlog_final_dt071/dt071_generate_app_logs.py) và [dt071_secret_experiment.py](sdlog_final_dt071/dt071_secret_experiment.py).
  - Bảng tổng hợp đầy đủ tại [final_comparison_report.md](sdlog_final_dt071/final_comparison_report.md) và [final_benchmark_summary.csv](sdlog_final_dt071/final_benchmark_summary.csv).

## Tóm tắt kết quả nổi bật

- **Tái lập SDLog RQ2 trên Android**: `P 91.79% | R 73.93% | F1 81.90%` (tác giả Bảng 5: `80.5% / 89.9% / 84.9%`; Regex baseline trên Android: `F1 41.16% – 42.45%`).
- **Modified SDLog (TB Macro 4 tập LogHub RQ2)**: `P 81.81% | R 66.63% | F1 70.24%` (tăng **`+10.02` điểm % F1** và **`+11.30` điểm % Recall** so với Baseline chạy cùng máy `60.22%`).
- **DT071 JSON App Logs (`700` log có secret & từ khóa nhiễu)**: `P 98.18% | R 98.34% | F1 98.26%`, **Secret Recall `99.79%`**, **False Redaction Rate `0.9005%`**, độ trễ **`15.921 ms/log`**.

> Ghi chú: Trọng số mô hình (`*.safetensors`, `checkpoints/`) và môi trường `.venv_sdlog/` được loại trừ qua `.gitignore` theo giới hạn dung lượng GitHub; xem hướng dẫn chạy lại trong `sdlog_rq2_android/README.md` và `sdlog_final_dt071/README.md`.
