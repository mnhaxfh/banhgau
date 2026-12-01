# Từ điển Anh–Việt đi kèm Bánh Gấu

`entries.tsv.gz` chứa các mục tiếng Anh có nghĩa tiếng Việt trong dữ liệu Wiktionary tiếng Việt do Kaikki và Wiktextract trích xuất. Bánh Gấu giữ lại từ, IPA khi có, loại từ và nghĩa tiếng Việt. Loại từ thông dụng được đổi sang nhãn tiếng Việt.

- [Wiktionary tiếng Việt và những người đóng góp](https://vi.wiktionary.org/)
- [Nguồn JSONL của Kaikki](https://kaikki.org/viwiktionary/rawdata.html)
- [Giấy phép Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/) và [điều khoản tái sử dụng nội dung Wikimedia](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content)
- SHA-256 của tệp JSONL nén được dùng là `1f0abd21982660b5fc2eff5eb3fbacbed2d9fe8f476af794dbed0d927ffb8187`.

Chạy `python -m scripts.build_open_dictionary` từ thư mục ứng dụng để tạo lại chỉ mục SQLite FTS5 từ bản TSV này. Để cập nhật bản dữ liệu, tải JSONL nén từ nguồn trên rồi chạy `python -m scripts.build_open_dictionary --extract DUONG_DAN_JSONL_GZ`. Ghi lại SHA-256 mới cùng thay đổi dữ liệu và thông tin nguồn.
