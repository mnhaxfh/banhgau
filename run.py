"""
run.py
------
Script khởi chạy MochiVocab trực tiếp từ thư mục gốc hoặc thư mục con.
Tự động thiết lập đường dẫn và nạp môi trường ảo nếu có.
"""

import os
import sys
from pathlib import Path

# Đảm bảo đường dẫn tới package app chính xác
current_dir = Path(__file__).resolve().parent
mochi_sub_dir = current_dir / "mochivocab_app"

if mochi_sub_dir.exists() and (mochi_sub_dir / "main.py").exists():
    os.chdir(str(mochi_sub_dir))
    sys.path.insert(0, str(mochi_sub_dir))
else:
    sys.path.insert(0, str(current_dir))

# Chạy ứng dụng
from main import main

if __name__ == "__main__":
    main()
