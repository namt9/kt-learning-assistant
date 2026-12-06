# So sánh LLM thuần / Rule-based / Hybrid

> Sinh tự động bởi `python -m backend.app.evaluation.compare`. Không sửa tay.

- Dữ liệu: 270 bài nộp có nhãn đúng (`mutants.jsonl`), mỗi bài chạy qua mọi cấu hình bên dưới.
- LLM: không có.
- Precision / recall / F1 tính trên các mã lỗi có nhãn đúng; dòng đúng: chỉ ra dòng bị cài lỗi, lệch tối đa 1 dòng.

## Xác định lỗi

| Cấu hình | P | R | F1 | Đúng hoàn toàn | Dòng đúng | Mã ngoài danh mục |
|---|---|---|---|---|---|---|
| v0: công cụ thô | 0.60 | 0.79 | 0.68 | 33% | 54% | 33 |
| Rule-based | 0.87 | 0.77 | 0.82 | 50% | 54% | 33 |

### Khoảng tin cậy 95% của F1 (bootstrap 2000 lần theo bài nộp)

| Cấu hình | F1 | Khoảng tin cậy 95% | Hybrid − cấu hình này |
|---|---|---|---|
| v0: công cụ thô | 0.68 | [0.65, 0.71] | – |
| Rule-based | 0.82 | [0.79, 0.84] | – |

Hiệu F1 tính trên cùng các lần lấy mẫu; khoảng không chứa 0 thì khác biệt có ý nghĩa ở mức 95%.

## Độ tin cậy và chi phí

| Cấu hình | Mã LLM bịa bị chặn | Lùi về luật | Lỗi LLM | Nghi lộ lời giải | Thời gian (trung vị / trung bình) |
|---|---|---|---|---|---|
| Rule-based | 0 | 0% | 0% | 0% | 0.0s / 0.0s |

## Recall theo loại lỗi

| Lỗi | Số bài | v0: công cụ thô | Rule-based |
|---|---|---|---|
| ARRAY_OOB | 5 | 100% | 100% |
| ASSIGN_IN_COND | 13 | 100% | 100% |
| DANGLING_PTR | 15 | 80% | 80% |
| DOUBLE_FREE | 15 | 40% | 40% |
| FORMAT_MISMATCH | 26 | 96% | 96% |
| INFINITE_LOOP | 90 | 66% | 66% |
| INT_DIVISION | 9 | 100% | 100% |
| INT_OVERFLOW | 8 | 62% | 62% |
| MEM_LEAK | 13 | 69% | 69% |
| MISSING_BRACES | 8 | 100% | 100% |
| NULL_DEREF | 12 | 100% | 75% |
| OFF_BY_ONE | 83 | 45% | 45% |
| SCANF_MISSING_AMP | 104 | 100% | 100% |
| STRAY_SEMICOLON | 22 | 100% | 100% |
| SYNTAX_ERROR | 3 | 100% | 100% |
| UNDECLARED_ID | 8 | 100% | 100% |
| UNINIT_VAR | 27 | 100% | 74% |

## Đọc kết quả

- Hybrid = lỗi do công cụ kiểm chứng + lỗi LLM đề xuất thêm khi bài chưa đạt test (chỉ giữ nếu mã có trong KG và chỉ đúng dòng có thật). Recall Hybrid cao hơn Rule-based nhờ phần LLM đề xuất; LLM lỗi thì Hybrid lùi về Rule-based. Chất lượng giải thích: xem `docs/rubric_report.md`.
- "Nghi lộ lời giải" là kiểm tra tự động thô (từ 3 dòng trông như code trong lời giải thích); cần người đọc lại các trường hợp bị đánh dấu.
- Luật khử nhiễu cho bài nộp của mỗi bài tập chỉ học từ các bài tập còn lại (leave-one-problem-out), nên Rule-based và Hybrid không được lợi từ việc học và thử trên cùng dữ liệu.
- "Dòng đúng" so với dòng bị cài lỗi; công cụ thường báo dòng lỗi biểu hiện (ví dụ bỏ `= 0` ở dòng khai báo nhưng gcc báo ở dòng cộng dồn), nên chỉ số này thấp hơn thực tế.
- Lỗi do máy cài vào lời giải mẫu, chưa phải bài làm thật của sinh viên.
