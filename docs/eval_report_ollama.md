# So sánh LLM thuần / Rule-based / Hybrid

> Sinh tự động bởi `python -m backend.app.evaluation.compare`. Không sửa tay.

- Dữ liệu: 30 bài nộp có nhãn đúng (`mutants.jsonl`), mỗi bài chạy qua mọi cấu hình bên dưới.
- LLM: ollama:qwen2.5:7b-instruct.
- Precision / recall / F1 tính trên các mã lỗi có nhãn đúng; dòng đúng: chỉ ra dòng bị cài lỗi, lệch tối đa 1 dòng.

## Xác định lỗi

| Cấu hình | P | R | F1 | Đúng hoàn toàn | Dòng đúng | Mã ngoài danh mục |
|---|---|---|---|---|---|---|
| v0: công cụ thô | 0.60 | 0.81 | 0.69 | 37% | 53% | 5 |
| Rule-based | 0.97 | 0.79 | 0.87 | 63% | 53% | 5 |
| LLM thuần | 0.47 | 0.49 | 0.48 | 27% | 45% | 3 |
| Hybrid | 0.95 | 0.79 | 0.86 | 63% | 53% | 5 |

### Khoảng tin cậy 95% của F1 (bootstrap 2000 lần theo bài nộp)

| Cấu hình | F1 | Khoảng tin cậy 95% | Hybrid − cấu hình này |
|---|---|---|---|
| v0: công cụ thô | 0.69 | [0.61, 0.78] | [+0.10, +0.23] (có ý nghĩa) |
| Rule-based | 0.87 | [0.81, 0.93] | [-0.03, +0.00] (chưa có ý nghĩa) |
| LLM thuần | 0.48 | [0.35, 0.62] | [+0.26, +0.50] (có ý nghĩa) |
| Hybrid | 0.86 | [0.79, 0.92] | – |

Hiệu F1 tính trên cùng các lần lấy mẫu; khoảng không chứa 0 thì khác biệt có ý nghĩa ở mức 95%.

## Độ tin cậy và chi phí

| Cấu hình | Mã LLM bịa bị chặn | Lùi về luật | Lỗi LLM | Nghi lộ lời giải | Thời gian (trung vị / trung bình) |
|---|---|---|---|---|---|
| Rule-based | 0 | 0% | 0% | 0% | 0.0s / 0.0s |
| LLM thuần | 0 | 0% | 3% | 0% | 130.4s / 144.0s |
| Hybrid | 0 | 3% | 0% | 0% | 126.0s / 131.8s |

## Recall theo loại lỗi

| Lỗi | Số bài | v0: công cụ thô | Rule-based | LLM thuần | Hybrid |
|---|---|---|---|---|---|
| ASSIGN_IN_COND | 3 | 100% | 100% | 100% | 100% |
| DANGLING_PTR | 1 | 100% | 100% | 0% | 100% |
| DOUBLE_FREE | 1 | 100% | 100% | 100% | 100% |
| FORMAT_MISMATCH | 3 | 67% | 67% | 67% | 67% |
| INFINITE_LOOP | 10 | 70% | 70% | 30% | 70% |
| INT_OVERFLOW | 1 | 100% | 100% | 0% | 100% |
| MEM_LEAK | 1 | 100% | 100% | 0% | 100% |
| NULL_DEREF | 2 | 100% | 50% | 0% | 50% |
| OFF_BY_ONE | 9 | 44% | 44% | 89% | 44% |
| SCANF_MISSING_AMP | 9 | 100% | 100% | 11% | 100% |
| STRAY_SEMICOLON | 3 | 100% | 100% | 33% | 100% |
| SYNTAX_ERROR | 1 | 100% | 100% | 100% | 100% |
| UNDECLARED_ID | 1 | 100% | 100% | 100% | 100% |
| UNINIT_VAR | 2 | 100% | 100% | 100% | 100% |

## Đọc kết quả

- Hybrid = lỗi do công cụ kiểm chứng + lỗi LLM đề xuất thêm khi bài chưa đạt test (chỉ giữ nếu mã có trong KG và chỉ đúng dòng có thật). Recall Hybrid cao hơn Rule-based nhờ phần LLM đề xuất; LLM lỗi thì Hybrid lùi về Rule-based. Chất lượng giải thích: xem `docs/rubric_report.md`.
- "Nghi lộ lời giải" là kiểm tra tự động thô (từ 3 dòng trông như code trong lời giải thích); cần người đọc lại các trường hợp bị đánh dấu.
- Rule-based và Hybrid dùng luật khử nhiễu khai phá từ chính tập dữ liệu này, nên số đo trên đây lạc quan (đánh giá trên dữ liệu đã học). Số đo không bị ảnh hưởng: chạy với `--lopo-rules` (`docs/eval_report_lopo.md`).
- "Dòng đúng" so với dòng bị cài lỗi; công cụ thường báo dòng lỗi biểu hiện (ví dụ bỏ `= 0` ở dòng khai báo nhưng gcc báo ở dòng cộng dồn), nên chỉ số này thấp hơn thực tế.
- Lỗi do máy cài vào lời giải mẫu, chưa phải bài làm thật của sinh viên.
