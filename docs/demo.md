# Hướng dẫn kiểm thử và demo

Dùng cho buổi tập (7–8/12) và buổi thuyết trình 9/12. Slide "Demo" là slide 6 trong bộ slide (sau slide "Suy luận lai").

## 1. Chuẩn bị một lần trên máy demo

```bash
git pull
cp .env.example .env          # điền ANTHROPIC_FOUNDRY_API_KEY, ANTHROPIC_FOUNDRY_RESOURCE, CLAUDE_MODEL
docker compose up -d --build  # lần đầu mất vài phút: build sandbox + backend, kéo Neo4j
```

Mở trình duyệt:

| Trang | Địa chỉ |
|---|---|
| v1 (trợ lý) | http://localhost:8000 |
| v0 (hệ nền) | http://localhost:8000/v0 |
| KG viewer | http://localhost:8000/kg-viewer |
| API | http://localhost:8000/docs |
| Neo4j Browser (nếu bị hỏi về KG) | http://localhost:7474 |

Tắt: `docker compose down` (dữ liệu nằm trong volume, không mất).

## 2. Kiểm tra trước giờ demo (khoảng 5 phút)

```bash
docker compose ps                    # app và neo4j: running, sandbox: exited (0) là bình thường
python scripts/smoke_demo.py         # nộp bài thử, bài TLE, chat, hồ sơ; cuối cùng in "KẾT QUẢ: ỔN"
python scripts/smoke_demo.py --mode rule   # nếu mất mạng: kiểm tra phần không cần LLM
```

Nộp bài với LLM mất khoảng 20–40 giây; bài TLE khoảng 45 giây (chạy hết thời gian của từng test).

Kiểm tra code (đúng các bước của CI, chạy trong môi trường Python của repo):

```bash
ruff check . && ruff format --check .
python -m backend.app.kg.load --check --quiet
pytest -q                            # test Docker sandbox chạy khi đã có image kt-sandbox
# test Neo4j dùng một Neo4j RIÊNG (test xoá dữ liệu), không đụng tới bản demo:
docker run -d --name neo4j-test -p 7688:7687 -e NEO4J_AUTH=neo4j/testpassword neo4j:5
NEO4J_TEST_URI=bolt://localhost:7688 pytest backend/tests/test_kg_neo4j.py
docker rm -f neo4j-test
```

## 3. Kịch bản demo (3 phút, trong tổng 10 phút trình bày)

Thời lượng gợi ý: bước 1–2 khoảng 45 giây, bước 3 khoảng 60 giây, bước 4–5 khoảng 45 giây, bước 6 khoảng 30 giây. Bước 7 bỏ qua nếu hết giờ (slide "v0 → v1" đã nói phần này).

Dùng một mã sinh viên mới cho mỗi buổi (ví dụ `sv_demo_0912`), để hồ sơ năng lực bắt đầu từ đầu và không lẫn với lần tập.

1. **Mở v1, nhập mã sinh viên, chọn P001.** Nói: giao diện giữ bố cục của v0, cột phải có ba tab.
2. **Dán code có 3 lỗi** (`data/demo/p001_ba_loi.c`: `sum` chưa khởi tạo, vòng lặp `i <= n`, mảng `a[100]` nhỏ hơn giới hạn đề), chế độ Hybrid, bấm Nộp bài. Trong lúc chờ (khoảng 30 giây với LLM cloud, ngay lập tức ở chế độ luật + KG), giải thích năm bước của Orchestrator.
3. **Tab Kết quả:**
   - dải trace năm bước, mỗi bước có thời gian;
   - mỗi lỗi có giải thích theo đúng dòng code và hướng sửa, không đưa sẵn lời giải;
   - lỗi do LLM đề xuất thêm (công cụ không báo) có viền nét đứt và nhãn "LLM đề xuất · công cụ chưa kiểm chứng". LLM không phải lần nào cũng đề xuất thêm; nếu lần nộp này không có nhãn, nói ngắn gọn và đi tiếp;
   - lộ trình gợi ý bên dưới.
4. **Bấm một khái niệm** (ví dụ "Chỉ số và biên của mảng"): KG viewer mở đúng node, thấy mẫu lỗi và hành động sư phạm nối tới nó.
5. **Tab Hỏi trợ lý:** hỏi "Vì sao biến sum phải gán bằng 0 trước vòng lặp?". Chỉ vào dòng nguồn dưới câu trả lời (agent nào, LLM nào).
6. **Tab Hồ sơ năng lực:** khái niệm cần cải thiện, lỗi hay gặp, phong cách học. Chỉ lướt qua, không làm bảng hỏi khi demo.
7. **(Nếu còn giờ) So với v0:** mở `/v0`, dán cùng code, nộp. Chỉ ra: cùng kết quả chấm, nhưng lỗi chỉ kèm câu gợi ý cố định, có cảnh báo trùng, không có lộ trình.

Chỉ khi bị hỏi thêm: nộp `data/demo/p001_vong_lap_vo_han.c` để cho thấy sandbox cắt chương trình lặp vô hạn (TLE) và luật tự viết bắt được lỗi `while (1)` không có lối thoát.

Lưu ý: `sum` chưa khởi tạo mang giá trị rác, nên số test đạt có thể khác giữa các lần nộp (1/3 hoặc 2/3). Nếu bị hỏi, đó chính là biểu hiện của lỗi.

## 3b. Không có khoá LLM trên cloud (tình trạng từ 26/11)

Khoá Azure dùng để gọi Claude và GPT đã hết hạn. Demo vẫn chạy đủ luồng, theo cách sau:

- **Demo trực tiếp ở chế độ "Chỉ luật + KG".** Đặt `LLM_PROVIDERS=` (để trống) trong `.env` rồi `docker compose up -d app`. Chấm bài, khử nhiễu, chẩn đoán bằng luật kèm tri thức KG, lộ trình học, KG viewer, hồ sơ năng lực và chat (định tuyến bằng luật, trả lời từ KG) đều chạy ngay, không phải chờ.
- **Phần giải thích bằng LLM:** chiếu ảnh chụp lúc chạy với Claude Sonnet (slide 6 và `docs/img/ui/`), hoặc video quay với Ollama (mục 5). Nói rõ: "Khoá LLM trên cloud của nhóm đã hết hạn; khi không có LLM, hệ tự lùi về luật, và đây chính là lý do thiết kế Hybrid có đường dự phòng."
- **Muốn chạy LLM thật trên máy:** `docker compose --profile ollama up -d`, đặt `LLM_PROVIDERS=ollama` và `OLLAMA_NUM_THREAD=6`. Mỗi lần nộp mất 2–3 phút trên CPU, nên chỉ dùng để quay video, không dùng khi demo trực tiếp.
- Nếu trong nhóm có ai có khoá Anthropic API cá nhân: đặt `ANTHROPIC_API_KEY=...` và `LLM_PROVIDERS=claude`, xoá hai dòng `ANTHROPIC_FOUNDRY_*` trong `.env`; hệ dùng lại được Claude ngay.
- Kiểm tra nhanh khi không có LLM: `python scripts/smoke_demo.py --mode rule`.

## 4. Khi có sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Nộp bài quay mãi, không trả kết quả | LLM chậm hoặc mất mạng: chọn chế độ "Chỉ luật + KG" rồi nộp lại; vẫn có chẩn đoán và lộ trình |
| Chẩn đoán ghi "giải thích bằng luật" dù chọn Hybrid | LLM lỗi nên hệ tự lùi về luật (đúng thiết kế); kiểm tra khoá trong `.env` sau buổi demo |
| Lệnh `docker` treo, không phản hồi | `systemctl --user stop docker-desktop && systemctl --user start docker-desktop`, rồi `docker compose up -d` |
| Cổng 8000 đã bị chiếm | Tắt server dev đang chạy (`uvicorn`) rồi `docker compose up -d` lại |
| KG viewer trống | `docker compose restart app` (app nạp lại KG khi khởi động) |
| Không có mạng hoàn toàn | `docker compose --profile ollama up -d`, đặt `LLM_PROVIDERS=ollama` trong `.env`, `docker compose up -d app`. Ollama chậm (vài phút mỗi bài), nên dùng chế độ rule khi demo |
| Mọi cách đều hỏng | Chiếu video dự phòng (mục 5) hoặc ảnh chụp trong `docs/img/ui/` |

## 5. Quay video dự phòng (trước buổi tập 7/12)

Quay đúng kịch bản ở mục 3, khoảng 3–4 phút, độ phân giải 1920×1080. Trên Ubuntu có thể dùng OBS hoặc phím tắt quay màn hình của GNOME (Ctrl+Shift+Alt+R). Cắt bớt đoạn chờ LLM. Lưu video ngoài repo (file lớn) và mang theo bản sao trên USB.
