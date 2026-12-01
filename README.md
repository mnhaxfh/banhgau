# Bánh Gấu

Bánh Gấu là ứng dụng học từ vựng Anh–Việt theo năm mốc ôn tập. Bản web dùng React, FastAPI và từ điển SQLite FTS5. Bản online dùng tài khoản Google và PostgreSQL để mỗi người có sổ tay riêng.

[Mở Bánh Gấu trên Render](https://banhgau-3my2.onrender.com/)

## Chạy trên máy

Trên Windows, cài Python, Node.js rồi chạy `./run-web.ps1` trong PowerShell. Mở [Bánh Gấu local](http://127.0.0.1:5173/). Lần đầu trên một checkout mới, launcher tạo từ điển từ dữ liệu mở đi kèm. Nếu máy đã có từ điển và tiến độ local, launcher tiếp tục dùng hồ sơ đó. Xem [hướng dẫn sử dụng](mochivocab_app/README.md) và [nguồn từ điển](mochivocab_app/data/open_dictionary/README.md).

## Triển khai Render Free

1. Tạo một project **Supabase Free** ở Singapore. Áp dụng `deploy/migrations/001_learning.sql` bằng tài khoản quản trị. Đặt mật khẩu mạnh cho role `banhgau_app` qua lệnh tương tác `\password banhgau_app` trong `psql`. Sao chép thông tin **Session pooler** từ hộp thoại **Connect** của Supabase, đổi tên đăng nhập thành `banhgau_app.<project-ref>` và dùng mật khẩu của role này.
2. Khi **Web CI** trên `main` đã xanh, cấp quyền cho GitHub App **Render** trên repo `mnhaxfh/banhgau` và chọn repo đó trong **New Blueprint**. Blueprint tạo một Docker Web Service ở Singapore với **After CI Checks Pass** và health check `/api/health`.
3. Nhập `DATABASE_URL`, `SUPABASE_URL` và `SUPABASE_PUBLISHABLE_KEY` trong Render. URL Postgres dùng role `banhgau_app` với TLS. Supabase Auth cần một JWKS signing key `ES256` hoặc `RS256`. Tạo khóa Google OAuth Web Application trong Google Cloud và dán Client ID và Client Secret vào **Supabase Auth → Google**. Bật mở đăng ký cho Google và tắt các phương thức đăng nhập khác.
4. Trong Google Cloud, thêm URL Render vào **Authorized JavaScript origins** và `https://<project-ref>.supabase.co/auth/v1/callback` vào **Authorized redirect URIs**. Trong Supabase Auth, đặt **Site URL** là URL Render và thêm `https://<service>.onrender.com/auth/callback` vào danh sách redirect. Dùng Google OAuth cho người dùng bên ngoài và xuất bản màn hình chấp thuận trước khi mở đăng ký.
5. Mở URL Render, kiểm tra đăng nhập và hoàn thành một câu ôn. Thực hiện thêm một lần với tài khoản thứ hai để kiểm tra hai sổ tay độc lập. Kiểm tra `/api/health` và trạng thái commit đang chạy trong Render.

Thông tin kết nối Postgres và Google OAuth lưu trong dashboard của dịch vụ. Mỗi tài khoản online bắt đầu trống. Sau khi khởi động lại, kết quả đã chấm vẫn nằm trong Postgres và người dùng có thể bắt đầu lại từ các từ còn đến hạn.

Docker xác minh TLS của Supabase bằng `verify-full` và chứng chỉ CA công khai trong `deploy/supabase-root.crt`. Lấy chứng chỉ mới từ **Database Settings → Download certificate** khi Supabase đổi CA. Biến `BANHGAU_DATABASE_CA_FILE` có thể trỏ đến đường dẫn CA khác nếu chạy ngoài Docker.

Khi thay đổi schema, áp dụng migration bổ sung tương thích tại Supabase trước khi hợp nhất mã dùng schema mới. Theo dõi hạn mức tại dashboard của Render và Supabase. Render Free tạm ngủ khi ít truy cập. Supabase Free có thể tạm dừng dự án không hoạt động và có thể mở lại từ dashboard.
