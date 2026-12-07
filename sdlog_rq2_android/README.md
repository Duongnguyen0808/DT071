# Tái lập SDLog RQ2 trên tập Android (DT071)

Thư mục này chứa toàn bộ dữ liệu chia tách, script huấn luyện/đánh giá, checkpoint tốt nhất, log chạy thật, kết quả baseline regex và bảng đối chiếu với Bảng 5 của bài báo **SDLog: A Deep Learning Framework for Detecting Sensitive Information in Software Logs** (Aghili et al., *ACM TOSEM* 2026, DOI: `10.1145/3833386`).

## 1. Nguồn chính thức & Phiên bản đã xác minh

- **Bài báo**: Aghili et al. (2026), *ACM Transactions on Software Engineering and Methodology (TOSEM)*, DOI: `https://doi.org/10.1145/3833386` (bản lưu cục bộ: [SDLog_2505.14976v1.pdf](../SDLog_2505.14976v1.pdf))
- **Repo tác giả**: `https://github.com/mooselab/SDLog` (clone tại [../SDLog](../SDLog))
- **Commit SHA**: `11ded5ab3794bf9970cae4e71f0f1fedce7c1d2e`
- **Model nền**: `microsoft/codebert-base` (8 nhãn IOB: `B-CONFIG`, `B-ID`, `B-MAC`, `B-NET`, `B-PATH`, `B-URL`, `B-USER`, `O`)
- **Dữ liệu đã gán nhãn**: 16 tập trong [../SDLog/annotated_data/main/](../SDLog/annotated_data/main/), tổng `32.000` dòng log (`2.000` dòng/tập), `231.587` token, `0` lỗi định dạng. Riêng `Android_2k.log_structured.txt` gồm `2.000` dòng log, `10.797` token, `257` thực thể nhạy cảm (`250 B-ID`, `7 B-PATH`).

## 2. Môi trường thực thi & Cấu hình đã dùng

- **Môi trường Python riêng**: [../.venv_sdlog](../.venv_sdlog) (`Python 3.13.15`, Windows 11, GPU `NVIDIA GeForce RTX 3050 Laptop GPU`)
- **Các thư viện cốt lõi đã cài & xác minh**:
  - `torch==2.7.0+cu126`, `transformers==4.51.3`, `datasets==2.19.1`, `evaluate==0.4.3`, `accelerate==0.26.0`, `seqeval==1.2.2`, `scikit-learn==1.6.1`, `numpy==2.2.5`
- **Thiết kế LOOCV & Siêu tham số**:
  - **Hold-out Android tuyệt đối**: toàn bộ `2.000` dòng của `Android_2k.log_structured.txt` chỉ nằm trong tập test ([data/test_android.txt](data/test_android.txt)).
  - **Train / Validation từ 15 tập còn lại** (`seed=42`): mỗi tập chia 90% train (`1.800` dòng) / 10% validation (`200` dòng) -> tổng `27.000` train ([data/train.txt](data/train.txt)) và `3.000` validation ([data/val.txt](data/val.txt)).
  - **Cấu hình huấn luyện**: `CrossEntropyLoss`, `AdamW`, `learning_rate=5e-5`, `weight_decay=0.01`, `num_train_epochs=2` (`27.000` bước), `lr_scheduler_type="linear"`, `eval_strategy="steps"`, `eval_steps=300`, `save_steps=300`, `load_best_model_at_end=True`, `metric_for_best_model="eval_loss"`, `per_device_train_batch_size=2`, `seed=42`.
  - **Evaluator**: dùng đúng hàm `compute_metrics_entity(..., p_match=True)` trong [../SDLog/utils/eval.py](../SDLog/utils/eval.py), chỉ chạy trên `SDLog Main` (không dùng `SDLog Net`, đúng theo Bảng 5 của bài báo).

### Các điều chỉnh kỹ thuật bắt buộc & tác động tới khả năng so sánh

1. **Cách chia validation `val_ratio=0.10` (`seed=42`)**: Repo gốc (`scripts/2-fine-tuning_SDLog/fine_tuning.py`) để comment `# eval_dataset=tokenized_datasets["validation"]` và không kèm sẵn file chia validation cho LOOCV. Việc tách `3.000` dòng validation từ 15 tập nguồn đảm bảo không rò rỉ dữ liệu Android khi chọn checkpoint theo `eval_loss`, đồng thời làm tập train còn `27.000` dòng thay vì `30.000`.
2. **`per_device_eval_batch_size=32`** (thay vì `2` cho lúc evaluation): chỉ tăng tốc bước forward đánh giá trên GPU, **không ảnh hưởng** tới gradient huấn luyện, trọng số hay kết quả dự đoán (`per_device_train_batch_size=2` giữ nguyên).
3. **Bỏ `data_seed` khỏi `TrainingArguments`**: thư viện `accelerate==0.26.0` (theo `requirements.txt` của tác giả) báo `NotImplementedError` nếu truyền `data_seed`; vẫn giữ `seed=42` và `set_seed(42)`.
4. **Bỏ qua `spacy==3.7.2` khi cài `.venv_sdlog`**: kiểm tra toàn bộ mã nguồn `SDLog` xác nhận không có file nào import `spacy`, và bản cũ không tương thích tốt trên Python 3.13.
5. **Khôi phục từ `checkpoint-13200`**: lượt train đầu ([run_rq2_android.log](run_rq2_android.log)) bị ngắt do server restart ở bước ~13.500 (`epoch ~1.0`), nên đã chạy nối tiếp giữ nguyên trạng thái optimizer/scheduler/best_metric từ `checkpoints/checkpoint-13200` ([run_rq2_android_resume.log](run_rq2_android_resume.log)) tới đủ `27.000` bước.

## 3. Lệnh chạy lại từ đầu

```powershell
# 1. Tạo môi trường & cài đúng bộ thư viện (nếu chưa có .venv_sdlog)
python -m venv .venv_sdlog
.\.venv_sdlog\Scripts\python.exe -m pip install torch==2.7.0 --index-url https://download.pytorch.org/whl/cu126
.\.venv_sdlog\Scripts\python.exe -m pip install datasets==2.19.1 evaluate==0.4.3 numpy==2.2.5 scikit-learn==1.6.1 transformers==4.51.3 seqeval==1.2.2 accelerate==0.26.0

# 2. Smoke test tùy chọn (dùng model công khai LogSensitiveResearcher/SDLog_main, KHÔNG dùng để đối chiếu Bảng 5)
.\.venv_sdlog\Scripts\python.exe -u .\sdlog_rq2_android\smoke_test.py

# 3. Huấn luyện đầy đủ 2 epoch RQ2 LOOCV (giữ Android làm test) và đánh giá
.\.venv_sdlog\Scripts\python.exe -u .\sdlog_rq2_android\run_rq2_android.py > .\sdlog_rq2_android\run_rq2_android.log 2>&1

# (Nếu bị gián đoạn giữa chừng, nối tiếp từ checkpoint gần nhất:)
.\.venv_sdlog\Scripts\python.exe -u .\sdlog_rq2_android\run_rq2_android.py --resume-from-checkpoint .\sdlog_rq2_android\checkpoints\checkpoint-13200 > .\sdlog_rq2_android\run_rq2_android_resume.log 2>&1

# 4. Chạy baseline regex trên cùng tập Android_2k (500 hoán vị ngẫu nhiên từ 8 mẫu Bảng 4)
.\.venv_sdlog\Scripts\python.exe .\sdlog_rq2_android\run_regex_baseline.py
```

## 4. Đường dẫn tới toàn bộ file kết quả

- **3 Bảng đối chiếu Markdown**: [comparison_table.md](comparison_table.md)
- **Bảng đối chiếu CSV**: [comparison_table.csv](comparison_table.csv)
- **Kết quả đánh giá SDLog trên Android_2k**: [android_eval_results.json](android_eval_results.json)
- **Kết quả Regex baseline trên Android_2k**: [regex_android_results.json](regex_android_results.json)
- **Cấu hình & môi trường thực nghiệm**: [run_config.json](run_config.json)
- **Lịch sử loss/eval theo từng 300 bước**: [trainer_state.json](trainer_state.json)
- **Model tốt nhất (`checkpoint-25500`, `eval_loss=0.002421`)**: [best_model](best_model)
- **Log train đầy đủ**: [run_rq2_android.log](run_rq2_android.log) và [run_rq2_android_resume.log](run_rq2_android_resume.log)

## 5. Kết luận dựa trên số liệu thực tế

- Với thiết kế LOOCV giữ toàn bộ `Android_2k` ngoài quá trình train/validation, mô hình SDLog tự huấn luyện từ `microsoft/codebert-base` (chọn `checkpoint-25500` tại `epoch 1.89`, `best_val_loss = 0.002421`) đạt **Precision = 91.79%**, **Recall = 73.93%**, **F1 = 81.90%** (`TP=190`, `FP=17`, `FN=67`, `Support=274`).
- So với mốc tác giả công bố ở Bảng 5 trên `Android` (`Precision 80.5%`, `Recall 89.9%`, `F1 84.9%`, `Support 313`), kết quả chạy trên máy đạt **Precision cao hơn +11.29 điểm phần trăm** (`FP=17`), nhưng **Recall thấp hơn -15.97 điểm phần trăm** (`FN=67`, toàn bộ nằm ở lớp `B-ID` với `183/250` thực thể đúng; lớp `B-PATH` đạt `7/7` = `100.0%`), dẫn tới **F1 thấp hơn -3.00 điểm phần trăm** (khác biệt có thể đến từ việc tách `10%` validation = `3.000` dòng khỏi 15 tập nguồn khiến tập train còn `27.000` dòng và khác biệt seed/checkpoint tốt nhất).
- So với baseline regex gồm 8 mẫu tốt nhất từ Bảng 4 chạy trên cùng tập `Android_2k` (`F1 = 41.16% – 42.45%` theo quy tắc `eval.py`, `426 FP` do `Username` bắt nhầm `userId=0` và `File path` bắt nhầm tên Activity Android), SDLog RQ2 vượt trội rõ rệt (+`39.45` đến +`40.74` điểm phần trăm F1 và giảm `FP` từ `426` xuống `17`).
