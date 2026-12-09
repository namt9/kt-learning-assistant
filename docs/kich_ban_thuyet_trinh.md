# Kịch bản thuyết trình (10 phút, tính cả demo)

Buổi thuyết trình 9/12/2026. Bộ slide: 9 slide chính, phụ lục chỉ mở khi trả lời câu hỏi. Lời nói dưới đây cũng nằm trong ghi chú người nói của từng slide (chế độ trình chiếu).

Tốc độ nói khoảng 150 tiếng mỗi phút; mỗi đoạn đã được viết vừa thời gian ghi bên cạnh. Không cần đọc thuộc từng chữ, nhưng giữ đúng ý và đúng con số.

Phân công gợi ý (nhóm đổi tuỳ ý): một người nói slide 1–5, một người làm demo (slide 6), một người nói slide 7–9. Ít người chuyển lượt thì ít mất thời gian.

| # | Slide | Thời gian | Cộng dồn |
|---|---|---|---|
| 1 | Bìa | 0:20 | 0:20 |
| 2 | Vấn đề | 0:40 | 1:00 |
| 3 | Kiến trúc | 1:00 | 2:00 |
| 4 | Knowledge Graph | 0:45 | 2:45 |
| 5 | Hybrid | 0:45 | 3:30 |
| 6 | Demo | 3:00 | 6:30 |
| 7 | Kết quả | 1:15 | 7:45 |
| 8 | v0 → v1 | 1:00 | 8:45 |
| 9 | Kết luận | 0:45 | 9:30 |

---

## Slide 1 · Bìa (0:20)

> Chào thầy cô và các bạn. Nhóm 1 xin trình bày Project 1: trợ lý học tập cho lập trình C/C++ dùng Multi-Agent và Knowledge Graph. Nhóm không có sẵn hệ cũ, nên đã tự xây hệ nền v0 trước, rồi mở rộng thành v1.

## Slide 2 · Vấn đề (0:40)

> Một lỗi rất quen của sinh viên năm nhất: quên dấu `&` trong `scanf`. gcc báo một cảnh báo về kiểu đối số, chạy thì báo lỗi phân đoạn. Cả hai đều đúng, nhưng sinh viên không biết phải sửa gì.
>
> Có ba vấn đề: thông báo viết cho người có kinh nghiệm; một lỗi gốc kéo theo nhiều cảnh báo; và sửa xong vẫn không biết nên học lại khái niệm nào. Hệ thống của nhóm giải quyết cả ba.

## Slide 3 · Kiến trúc (1:00)

> Mỗi lần nộp bài đi qua một Orchestrator năm bước, mỗi bước là một agent.
>
> Một: chấm bài trong sandbox, dùng lại bộ chấm của v0. Hai: khử nhiễu, bỏ các cảnh báo chỉ là hệ quả của lỗi gốc, bằng luật khai phá từ log. Ba: ghi bài nộp vào Knowledge Graph. Bốn: chẩn đoán, kết hợp luật, KG và LLM. Năm: gợi ý lộ trình học bằng suy luận trên KG.
>
> Bên cạnh là Chat Agent để hỏi đáp. Ý quan trọng nhất: mỗi bước đều có đường dự phòng. Neo4j tắt thì đọc tri thức từ file, LLM lỗi thì giải thích bằng luật, nên sinh viên luôn nhận được kết quả.

## Slide 4 · Knowledge Graph (0:45)

> Đây là chuỗi đề bài yêu cầu: bài làm thể hiện mẫu lỗi, mẫu lỗi được khắc phục bằng hành động sư phạm, hành động dạy khái niệm, khái niệm có quan hệ tiên quyết.
>
> KG hiện có 40 khái niệm, 23 mẫu lỗi, 37 hành động sư phạm, lưu trong Neo4j, kèm một ontology OWL sinh từ cùng nguồn. Ảnh bên phải là KG viewer đang mở lỗi lệch biên: thấy ngay khái niệm liên quan và các cách khắc phục.

## Slide 5 · Hybrid (0:45)

> Phần cốt lõi là suy luận lai. Luật quyết định lỗi nào chắc chắn có. KG cung cấp tri thức để giải thích. LLM chỉ được giải thích đúng các mã lỗi đã kiểm chứng, nên không bịa ra lỗi, và bị cấm viết hộ lời giải.
>
> Khi bài chưa đạt, LLM được đề xuất thêm lỗi logic mà công cụ bỏ sót, nhưng chỉ giữ nếu lỗi có trong KG và chỉ đúng dòng có thật. Những lỗi này được gắn nhãn "chưa kiểm chứng".

## Slide 6 · Demo (3:00)

Chuyển sang trình duyệt (localhost:8000). Làm theo `docs/demo.md` mục 3, bước 1–6; bỏ bước so với v0.

| Thời điểm | Thao tác | Nói |
|---|---|---|
| 0:00 | Nhập mã sinh viên mới, chọn P001 | "Đây là trang của sinh viên; bài P001 tính tổng dãy số." |
| 0:15 | Dán `data/demo/p001_ba_loi.c`, bấm Nộp bài | "Code này có ba lỗi: biến tổng chưa khởi tạo, vòng lặp chạy quá một phần tử, mảng nhỏ hơn giới hạn đề." |
| 0:30 | Tab Kết quả: chỉ thanh trace | "Năm agent chạy lần lượt, mỗi bước có thời gian." |
| 0:45 | Lướt từng lỗi | "Mỗi lỗi chỉ đúng dòng, giải thích vì sao sai và hướng sửa, nhưng không đưa sẵn code đúng." |
| 1:30 | Kéo xuống lộ trình, bấm một khái niệm | "Lộ trình được suy ra từ KG. Bấm vào khái niệm thì mở đúng node trên KG viewer." |
| 2:00 | Tab Hỏi trợ lý: "Vì sao biến sum phải gán bằng 0 trước vòng lặp?" | "Câu hỏi được định tuyến tới đúng agent; dưới câu trả lời ghi nguồn." |
| 2:30 | Tab Hồ sơ năng lực | "Hồ sơ ghi lại khái niệm cần cải thiện và lỗi hay gặp, cập nhật sau mỗi lần nộp." |
| 2:50 | Quay lại slide | "Đó là toàn bộ một lần nộp bài. Tiếp theo là kết quả đánh giá." |

Khoá LLM trên cloud đã hết hạn, nên demo trực tiếp chạy ở chế độ "Chỉ luật + KG". Khi đến bước giải thích lỗi, nói một câu:

> Khoá LLM trên cloud của nhóm đã hết hạn nên hệ đang tự lùi về luật, đúng như thiết kế dự phòng. Ảnh trên slide là kết quả khi có Claude.

Nếu demo hỏng: chiếu video dự phòng, không sửa lỗi trước mặt hội đồng.

## Slide 7 · Kết quả (1:15)

> Nhóm đánh giá trên 30 bài có lỗi cài sẵn, so bốn cấu hình.
>
> Từ v0 sang luật, precision tăng từ 0.60 lên 0.97, vì phần lớn cảnh báo thừa của v0 là hệ quả của một lỗi gốc, và luật khử nhiễu bỏ đúng chúng.
>
> Thêm LLM, recall tăng từ 0.79 lên 0.98. Rõ nhất là lỗi lệch biên vòng lặp: công cụ chỉ bắt được 44%, Hybrid bắt được 100%.
>
> Với LLM mạnh, Hybrid ngang LLM thuần, F1 0.95 so với 0.96. Nhưng khi đổi sang một LLM nhỏ chạy trên máy, LLM thuần tụt còn 0.48, còn Hybrid vẫn giữ 0.86 nhờ phần luật.

## Slide 8 · v0 → v1 (1:00)

> So với v0: phần chấm bài giữ nguyên; phát hiện lỗi có thêm luật khai phá và LLM có kiểm tra; 23 câu gợi ý cố định được thay bằng Knowledge Graph; và có thêm ba thứ v0 không có: lộ trình học, hồ sơ năng lực, hỏi đáp.
>
> Về số đo, F1 xác định lỗi tăng từ 0.69 lên 0.95. Điểm chất lượng giải thích do hai giám khảo LLM chấm mù tăng từ khoảng 3 lên gần 4.8 trên thang 5.

## Slide 9 · Kết luận (0:45)

> Tóm lại, mỗi thành phần làm phần việc nó giỏi nhất: luật xác định và kiểm chứng lỗi, KG cung cấp tri thức và lộ trình, LLM giải thích theo đúng code của sinh viên.
>
> Hạn chế chính là dữ liệu: lỗi được cài vào lời giải mẫu, chưa có bài làm thật của sinh viên.
>
> Cảm ơn thầy cô và các bạn đã lắng nghe. Nhóm sẵn sàng trả lời câu hỏi.

---

## Chuẩn bị trả lời câu hỏi

Mỗi câu trả lời khoảng 30 giây; nếu cần, mở slide phụ lục tương ứng.

| Câu hỏi có thể gặp | Ý trả lời | Slide phụ lục |
|---|---|---|
| Vì sao không dùng LangGraph? | Luồng nộp bài cố định năm bước, viết bằng Python thuần dễ đọc và dễ test; mỗi bước vẫn là một agent có trace và dự phòng riêng. | – |
| Luật khử nhiễu lấy từ đâu, có bị học trên dữ liệu test không? | Khai phá bằng Apriori trên log 270 bài. Có rủi ro đó, nên nhóm đo lại kiểu leave-one-problem-out: luật cho mỗi bài tập chỉ học từ các bài tập khác; F1 của phần luật 0.82 trên 270 bài. | Khai phá luật, Thực nghiệm |
| Hybrid không hơn LLM thuần thì làm Hybrid để làm gì? | Với LLM mạnh thì ngang; với LLM yếu (Ollama 7B) Hybrid 0.86 so với 0.48, khác biệt có ý nghĩa thống kê. Ngoài ra mỗi lỗi có nguồn rõ ràng, mã lỗi luôn nối được vào KG, và hệ chạy được khi không có LLM. | Ảnh hưởng của LLM |
| Làm sao biết giải thích của LLM tốt? | Rubric 5 tiêu chí, hai giám khảo LLM khác nhau chấm mù (Sonnet, GPT-5.5), cùng kết luận; thêm phiếu chấm tay. | Kết quả giải thích |
| Dữ liệu có đại diện cho sinh viên thật không? | Chưa: lỗi được cài vào lời giải mẫu. Đây là hạn chế chính; hướng tiếp theo là thu bài thật của một lớp. | Hạn chế |
| LLM có đưa lời giải cho sinh viên không? | Prompt cấm viết hộ lời giải; có kiểm tra tự động "nghi lộ lời giải", 0% trên tập đánh giá. | Hybrid |
| Cá nhân hoá cụ thể là gì? | Hồ sơ năng lực cập nhật sau mỗi lần nộp, phong cách học từ bảng hỏi ngắn, chọn hành động sư phạm hợp phong cách học từ KG. | Cá nhân hoá |
