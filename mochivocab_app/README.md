# Bánh Gấu — Học từ vựng theo 5 mốc ghi nhớ

Ứng dụng học từ vựng tiếng Anh dùng phương pháp ôn tập ngắt quãng (SRS), với bản web local và bản Windows.

## Chạy bản web

Từ thư mục chứa `run-web.ps1`, chạy lệnh sau bằng PowerShell. Máy cần Python và Node.js. Lần đầu script cài thư viện cho web vào `.venv-web` và `web/node_modules`.

```powershell
.\run-web.ps1
```

Mở [Bánh Gấu Web](http://127.0.0.1:5173/). Vite tự tải lại khi sửa giao diện. Nhấn `Ctrl+C` trong cửa sổ chạy để tắt cả frontend và API. Có thể đổi cổng bằng `-Port` và `-ApiPort`.

Lần đầu, web sao chép SQLite và cài đặt Windows sang `data/web`. Mỗi lần mở sau dùng lại hồ sơ web. Từ điển và âm thanh đã lưu có thể được đọc từ bản Windows, còn tiến độ và bộ đệm mới được ghi vào hồ sơ web. Trong **Cài đặt → Dữ liệu học thử**, nút **Nạp từ mẫu** chỉ thêm các từ còn thiếu.

Từ thư mục chứa `main.py`, kiểm tra bản build bằng `npm.cmd --prefix web run build`. Bộ kiểm thử trình duyệt chạy bằng `npm.cmd --prefix web run test:e2e` sau khi cài Chromium của Playwright (`npm.cmd --prefix web exec -- playwright install chromium`). Bộ kiểm thử dùng một hồ sơ SQLite tạm riêng.

## 5 mốc ghi nhớ

1. **Lật thẻ.** Xem từ và phiên âm, nghe phát âm, rồi lật để xem nghĩa và ví dụ nếu có. Chọn **Đã nhớ** hoặc **Chưa nhớ**.
2. **Điền theo nghĩa.** Nhìn nghĩa tiếng Việt và chữ cái đầu rồi gõ từ hoặc cụm từ tiếng Anh.
3. **Nghe và chọn.** Nghe phát âm ở 1× hoặc 0,7× rồi chọn từ tiếng Anh. Nếu âm thanh gặp lỗi, có thể thử lại hoặc bỏ qua. Bỏ qua không làm thay đổi lịch ôn.
4. **Điền trong câu.** Gõ từ còn thiếu ở dạng phù hợp với câu. Nếu chưa có câu ví dụ, bài ôn hiện nghĩa và loại từ để làm gợi ý.
5. **Tự nhớ.** Chỉ nhìn nghĩa tiếng Việt và gõ đầy đủ từ hoặc cụm từ tiếng Anh.

Từ mới đến hạn ngay sau khi thêm vào sổ tay. Trả lời đúng tăng một mốc, tối đa mốc 5. Trả lời sai giảm một mốc hoặc về mốc 1 theo cài đặt. Chu kỳ mặc định của mốc sau khi chấm lần lượt là **10 phút, 1 ngày, 3 ngày, 7 ngày và 21 ngày**. Khi chưa có từ đến hạn, ứng dụng hiển thị lần ôn tiếp theo.

Phát âm sử dụng MP3/WAV đã lưu, sau đó thử Edge TTS nếu có mạng hoặc dùng giọng tiếng Anh cài sẵn của Windows qua System.Speech. Tra từ luôn có nút phát thủ công. Có thể tắt tự phát trong Cài đặt.

## 🖥️ Các Phân Hệ Chính (Navigation)

- **🏠 Home (Dashboard):**
  - Lời chào theo thời gian trong ngày (sáng/chiều/tối).
  - Thẻ Hero thông báo số lượng từ tới hạn và nút `[ ⚡ Bắt đầu ôn tập ]`.
  - 4 chỉ số: Từ cần ôn, Chuỗi ngày học (Streak 🔥), Độ chính xác (Accuracy 🎯), Tổng từ vựng.
  - Trực quan hoá **Memory Progress**: 5 thẻ cấp độ S1..S5 kèm thanh phân bố tỷ lệ; click vào thẻ bất kỳ để mở **Stage View**.
- **📚 Sổ tay (Notebook):**
  - Quản lý toàn bộ từ vựng đã lưu.
  - Lọc theo thẻ: *Tất cả*, *Stage 1*, *Stage 2*, *Stage 3*, *Stage 4*, *Stage 5*, *⚡ Cần ôn ngay*.
  - Tìm kiếm trực tiếp, sắp xếp theo hạn ôn, từ A-Z, tỷ lệ đúng hoặc ngày thêm.
- **⚡ Ôn tập (Review Session):**
  - Trải nghiệm ôn tập không xao nhãng, hiển thị thanh tiến độ, badge cấp độ, nút phát âm thanh.
  - Banner phản hồi kết quả kèm hiệu ứng thăng/giảm Stage (`Stage X ➜ Stage Y ⬆️`).
  - Màn hình **Session Complete 🎉** hiển thị tỷ lệ chính xác, số từ thăng/giảm cấp độ, số câu bỏ qua và danh sách từ cần ôn lại.
- **📖 Tra từ (Dictionary):**
  - Tra cứu tức thời với FTS5 trong kho dữ liệu hơn 100,000 từ vựng.
  - Xem chi tiết phiên âm, loại từ, nghĩa đầy đủ, nghe phát âm và thêm vào sổ tay (tự động vào Stage 1).
- **📊 Thống kê (Statistics):**
  - Biểu đồ phân bố 5 Memory Stages.
  - Lịch sử hoạt động ôn tập 7 ngày gần nhất.
  - Tỷ lệ chính xác theo từng dạng bài tập.
  - Danh sách từ hay trả lời sai nhất.
- **⚙️ Cài đặt (Settings):**
  - Tuỳ chỉnh thời gian chu kỳ từng Stage (phút/ngày).
  - Chọn chính sách khi trả lời sai: *Giảm 1 cấp độ (Khuyên dùng)* hoặc *Reset về Stage 1*.
  - Bật/tắt tự động phát âm thanh.
  - Nút nạp dữ liệu mẫu thử nghiệm vào cả 5 Stages.

---

## ⌨️ Phím Tắt Tiện Lợi (Desktop Shortcuts)

- **1, 2, 3, 4** chọn đáp án sau khi âm thanh đã phát.
- **Phím cách** kích hoạt nút đang được chọn, gồm nút **Lật thẻ**.
- **Enter** nộp bài gõ từ hoặc kích hoạt nút đang được chọn.
- **Esc** mở hộp thoại dừng phiên ôn.

---

## 📁 Cấu Trúc Mã Nguồn

```text
mochivocab_app/
├── main.py                     # Điểm khởi chạy ứng dụng
├── requirements.txt            # Thư viện (PySide6, edge-tts)
├── app/
│   ├── database.py             # Quản lý SQLite (dictionary.db & user_data.db), migration
│   ├── dictionary.py           # Tra từ FTS5 (read-only)
│   ├── models.py               # Data models: Stage, UserVocabulary, Question, SessionSummary
│   ├── notebook.py             # CRUD sổ tay, tương thích ngược & đồng bộ user_vocabulary
│   ├── srs.py                  # Thuật toán Spaced Repetition 5 Memory Stages
│   ├── review_engine.py        # Sinh câu hỏi theo mốc, chấm điểm và điều phối phiên ôn
│   ├── stats.py                # Dịch vụ tính toán chỉ số thống kê, streak, tỷ lệ đúng
│   ├── settings.py             # Lưu trữ cài đặt người dùng (JSON)
│   ├── tts.py                  # Tổng hợp giọng đọc (Edge TTS / Windows System.Speech)
│   └── ui/
│       ├── main_window.py      # Cửa sổ chính với Sidebar Navigation
│       ├── theme.py            # Hệ thống thiết kế & Stylesheet (QSS)
│       ├── widgets/
│       │   ├── stage_badge.py         # Huy hiệu Stage 1..5
│       │   ├── stat_card.py           # Thẻ chỉ số thống kê
│       │   ├── stage_progress_bar.py  # Thanh phân đoạn tỷ lệ 5 stages
│       │   └── audio_button.py        # Nút phát âm thanh đa luồng
│       └── views/
│           ├── dashboard_view.py      # Màn hình chính
│           ├── notebook_view.py       # Sổ tay từ vựng
│           ├── review_view.py         # Phiên ôn tập
│           ├── dictionary_view.py     # Tra cứu từ điển
│           ├── stats_view.py          # Thống kê
│           ├── settings_view.py       # Cài đặt
│           └── stage_view.py          # Chi tiết từng Stage
├── scripts/
│   ├── import_dictionary.py    # Import từ điển text vào SQLite
│   ├── test_all_features.py    # Kiểm thử SRS, SQLite và cache âm thanh
│   └── test_review_ui.py       # Kiểm thử giao diện Qt offscreen
└── data/
    ├── dictionary.db           # CSDL từ điển (>100,000 từ)
    ├── user_data.db            # CSDL người dùng (notebook, user_vocabulary, review_history)
    └── audio_cache/            # Cache file âm thanh mp3/wav
```

---

## 🚀 Hướng Dẫn Chạy Ứng Dụng

1. **Kích hoạt môi trường ảo:**
   ```powershell
   .\venv\Scripts\activate
   ```

2. **Khởi chạy ứng dụng:**
   ```powershell
   python main.py
   ```

3. **Chạy bộ kiểm thử tự động** với database và cache tạm.
   ```powershell
   python -B -m unittest discover -s scripts -p "test_*.py" -v
   ```
