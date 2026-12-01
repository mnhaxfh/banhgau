"""
settings_view.py
----------------
Màn hình Cài đặt theo chuẩn UI/UX Pro Max:
- Điều chỉnh chu kỳ Spaced Repetition (5 stages)
- Chính sách xử lý khi trả lời sai (Downgrade policy)
- Tùy chọn âm thanh và nạp dữ liệu mẫu thử nghiệm
"""

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QSpinBox,
    QCheckBox,
    QFrame,
    QScrollArea,
    QMessageBox,
)
from PySide6.QtCore import Qt, Signal

from app.settings import load_settings, save_settings
from app.ui.widgets.audio_button import AudioButton
from app import notebook, database


class SettingsView(QWidget):
    settings_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("settingsView")
        self.setStyleSheet("background-color: #FAF9F6; color: #0F172A;")
        self.settings = load_settings()
        self._build_ui()
        self._load_values()

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background-color: #FAF9F6; border: none;")

        container = QWidget()
        container.setObjectName("scrollContent")
        container.setStyleSheet("background-color: #FAF9F6;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(36, 32, 36, 36)
        layout.setSpacing(24)


        # Header
        header = QVBoxLayout()
        header.setSpacing(4)
        title = QLabel("Cài đặt hệ thống")
        title.setStyleSheet("color: #0F172A; font-size: 26px; font-weight: 800; letter-spacing: -0.5px;")
        header.addWidget(title)

        subtitle = QLabel("Tùy biến thuật toán Spaced Repetition, chu kỳ 5 Memory Stages và âm thanh.")
        subtitle.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 500;")
        header.addWidget(subtitle)
        layout.addLayout(header)

        # 1. Nhóm SRS Algorithm
        srs_group = QFrame()
        srs_group.setObjectName("srsCard")
        srs_group.setStyleSheet(
            """
            #srsCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )

        srs_layout = QVBoxLayout(srs_group)
        srs_layout.setContentsMargins(20, 18, 20, 18)
        srs_layout.setSpacing(16)

        srs_title = QLabel("Thuật toán Spaced Repetition (SRS)")
        srs_title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        srs_layout.addWidget(srs_title)

        # Chính sách khi trả lời sai (Downgrade policy)
        pol_row = QVBoxLayout()
        pol_row.setSpacing(6)
        pol_label = QLabel("Quy tắc xử lý khi trả lời sai:")
        pol_label.setStyleSheet("color: #334155; font-size: 13px; font-weight: 600;")
        pol_row.addWidget(pol_label)

        self.downgrade_combo = QComboBox()
        self.downgrade_combo.addItems([
            "Giảm 1 cấp độ (Khuyên dùng: Stage 5 -> 4, 4 -> 3, 3 -> 2, 2 -> 1)",
            "Reset về Stage 1 (Cổ điển: rớt thẳng về vạch xuất phát)",
        ])
        self.downgrade_combo.setStyleSheet(
            """
            QComboBox {
                background-color: #FFFFFF;
                border: 1.5px solid #CBD5E1;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
                color: #0F172A;
            }
            QComboBox:focus { border-color: #10B981; }
            """
        )
        pol_row.addWidget(self.downgrade_combo)
        srs_layout.addLayout(pol_row)

        # Khoảng cách thời gian từng stage
        int_title = QLabel("Khoảng thời gian ôn tập cho từng cấp độ:")
        int_title.setStyleSheet("color: #334155; font-size: 13px; font-weight: 600; margin-top: 6px;")
        srs_layout.addWidget(int_title)

        self.spin_s1 = self._add_interval_row(srs_layout, "Stage 1 (Từ mới):", "phút", 1, 1440)
        self.spin_s2 = self._add_interval_row(srs_layout, "Stage 2 (Nhận biết):", "ngày", 1, 30)
        self.spin_s3 = self._add_interval_row(srs_layout, "Stage 3 (Ghi nhớ):", "ngày", 1, 60)
        self.spin_s4 = self._add_interval_row(srs_layout, "Stage 4 (Ngữ cảnh):", "ngày", 1, 120)
        self.spin_s5 = self._add_interval_row(srs_layout, "Stage 5 (Thành thạo):", "ngày", 1, 365)

        layout.addWidget(srs_group)

        # 2. Nhóm Âm thanh
        audio_group = QFrame()
        audio_group.setObjectName("audioCard")
        audio_group.setStyleSheet(
            """
            #audioCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )

        audio_layout = QVBoxLayout(audio_group)
        audio_layout.setContentsMargins(20, 18, 20, 18)
        audio_layout.setSpacing(14)

        audio_title = QLabel("Tùy chọn âm thanh & Phát âm")
        audio_title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        audio_layout.addWidget(audio_title)

        self.chk_auto_audio = QCheckBox("Tự động phát âm thanh khi vào câu hỏi mới")
        self.chk_auto_audio.setStyleSheet("color: #334155; font-size: 13px; font-weight: 600;")
        audio_layout.addWidget(self.chk_auto_audio)

        test_row = QHBoxLayout()
        test_lbl = QLabel("Kiểm tra loa / phát âm:")
        test_lbl.setStyleSheet("color: #64748B; font-size: 13px;")
        test_row.addWidget(test_lbl)

        test_btn = AudioButton(word="welcome", text=" 🔊 Thử phát âm (welcome)")
        test_row.addWidget(test_btn)
        test_row.addStretch(1)
        audio_layout.addLayout(test_row)

        layout.addWidget(audio_group)

        # 3. Dữ liệu thử nghiệm & Quản lý
        data_group = QFrame()
        data_group.setObjectName("dataCard")
        data_group.setStyleSheet(
            """
            #dataCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )

        data_layout = QVBoxLayout(data_group)
        data_layout.setContentsMargins(20, 18, 20, 18)
        data_layout.setSpacing(12)

        data_title = QLabel("Dữ liệu & Trải nghiệm mẫu")
        data_title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        data_layout.addWidget(data_title)

        data_desc = QLabel(
            "Bạn có thể nạp ngay các từ vựng mẫu được phân bổ đều vào cả 5 Memory Stages "
            "để trải nghiệm đầy đủ các dạng bài tập và tính năng của ứng dụng."
        )
        data_desc.setWordWrap(True)
        data_desc.setStyleSheet("color: #64748B; font-size: 13px; line-height: 1.4;")
        data_layout.addWidget(data_desc)

        seed_btn = QPushButton("🌱 Nạp từ vựng mẫu vào 5 Stages")
        seed_btn.setFixedHeight(38)
        seed_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        seed_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #ECFDF5;
                color: #065F46;
                border: 1px solid #A7F3D0;
                border-radius: 8px;
                font-weight: 700;
                font-size: 13px;
                padding: 0px 16px;
            }
            QPushButton:hover { background-color: #D1FAE5; }
            """
        )
        seed_btn.clicked.connect(self._on_seed_sample_words)
        data_layout.addWidget(seed_btn)

        layout.addWidget(data_group)

        # 4. Nút Lưu cài đặt
        self.save_btn = QPushButton("Lưu thay đổi")
        self.save_btn.setFixedHeight(44)
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.save_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #10B981;
                color: #FFFFFF;
                border: none;
                border-radius: 22px;
                padding: 0px 24px;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton:hover { background-color: #059669; }
            QPushButton:pressed { background-color: #047857; }
            """
        )
        self.save_btn.clicked.connect(self._on_save_clicked)
        layout.addWidget(self.save_btn)

        layout.addStretch(1)
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def _add_interval_row(self, parent_layout, label_text: str, unit_text: str, min_val: int, max_val: int) -> QSpinBox:
        row = QHBoxLayout()
        row.setSpacing(12)

        lbl = QLabel(label_text)
        lbl.setFixedWidth(160)
        lbl.setStyleSheet("color: #475569; font-size: 13px; font-weight: 600;")
        row.addWidget(lbl)

        spin = QSpinBox()
        spin.setRange(min_val, max_val)
        spin.setFixedWidth(100)
        spin.setStyleSheet(
            """
            QSpinBox {
                background-color: #FFFFFF;
                border: 1.5px solid #CBD5E1;
                border-radius: 8px;
                padding: 6px 10px;
                font-size: 13px;
                color: #0F172A;
            }
            QSpinBox:focus { border-color: #10B981; }
            """
        )
        row.addWidget(spin)

        unit_lbl = QLabel(unit_text)
        unit_lbl.setStyleSheet("color: #64748B; font-size: 13px;")
        row.addWidget(unit_lbl)
        row.addStretch(1)

        parent_layout.addLayout(row)
        return spin

    def _load_values(self) -> None:
        if self.settings.get("downgrade_policy") == "reset":
            self.downgrade_combo.setCurrentIndex(1)
        else:
            self.downgrade_combo.setCurrentIndex(0)

        self.spin_s1.setValue(self.settings.get("stage_1_interval_min", 10))
        self.spin_s2.setValue(self.settings.get("stage_2_interval_days", 1))
        self.spin_s3.setValue(self.settings.get("stage_3_interval_days", 3))
        self.spin_s4.setValue(self.settings.get("stage_4_interval_days", 7))
        self.spin_s5.setValue(self.settings.get("stage_5_interval_days", 21))

        self.chk_auto_audio.setChecked(self.settings.get("auto_play_audio", True))

    def _on_save_clicked(self) -> None:
        pol = "reset" if self.downgrade_combo.currentIndex() == 1 else "step_down"
        self.settings["downgrade_policy"] = pol
        self.settings["stage_1_interval_min"] = self.spin_s1.value()
        self.settings["stage_2_interval_days"] = self.spin_s2.value()
        self.settings["stage_3_interval_days"] = self.spin_s3.value()
        self.settings["stage_4_interval_days"] = self.spin_s4.value()
        self.settings["stage_5_interval_days"] = self.spin_s5.value()
        self.settings["auto_play_audio"] = self.chk_auto_audio.isChecked()

        try:
            save_settings(self.settings)
        except OSError:
            QMessageBox.warning(self, "Chưa lưu được", "Không ghi được cài đặt. Hãy thử lại.")
            return

        QMessageBox.information(self, "Đã lưu", "Cài đặt đã được cập nhật thành công!")
        self.settings_changed.emit()

    def _on_seed_sample_words(self, interactive: bool = True) -> None:
        """Nạp các từ mẫu chất lượng từ từ điển vào các stage khác nhau để test."""
        from datetime import datetime, timedelta
        sample_words = [
            ("abandon", 1, 0),     # Stage 1 (due)
            ("accurate", 1, 1),    # Stage 1 (later)
            ("brilliant", 2, 0),   # Stage 2 (due)
            ("challenge", 2, 2),   # Stage 2 (later)
            ("determine", 3, 0),   # Stage 3 (due)
            ("efficient", 3, 3),   # Stage 3 (later)
            ("fascinate", 4, 0),   # Stage 4 (due)
            ("genuine", 4, 7),     # Stage 4 (later)
            ("harmony", 5, 0),     # Stage 5 (due)
            ("innovative", 5, 21), # Stage 5 (later)
        ]

        added_cnt = 0
        now = datetime.now()
        now_iso = now.isoformat(timespec="seconds")
        today_iso = now.date().isoformat()

        conn_dict = database.get_dictionary_connection()
        conn_user = database.get_user_connection()

        try:
            for w, stage, due_offset_days in sample_words:
                drow = conn_dict.execute(
                    "SELECT word, phonetic, pos, meaning_vi FROM dictionary WHERE word = ? LIMIT 1;",
                    (w,),
                ).fetchone()

                if not drow:
                    continue

                nb_row = conn_user.execute("SELECT id FROM notebook WHERE word = ?;", (w,)).fetchone()
                if not nb_row:
                    cursor = conn_user.cursor()
                    cursor.execute(
                        """
                        INSERT INTO notebook (word, phonetic, pos, meaning_vi, level, added_date, next_review_date)
                        VALUES (?, ?, ?, ?, ?, ?, ?);
                        """,
                        (w, drow["phonetic"] or "", drow["pos"] or "", drow["meaning_vi"] or "", stage - 1, today_iso, today_iso),
                    )
                    word_id = cursor.lastrowid
                else:
                    word_id = nb_row["id"]

                if due_offset_days == 0:
                    next_iso = now_iso
                else:
                    next_iso = (now + timedelta(days=due_offset_days)).isoformat(timespec="seconds")

                conn_user.execute(
                    """
                    INSERT INTO user_vocabulary (
                        user_id, word_id, stage, next_review_at, last_review_at,
                        review_count, correct_count, wrong_count, streak,
                        ease_factor, interval_days, created_at, updated_at
                    ) VALUES (1, ?, ?, ?, NULL, ?, ?, 0, ?, 2.5, ?, ?, ?)
                    ON CONFLICT(word_id) DO UPDATE SET
                        stage = excluded.stage,
                        next_review_at = excluded.next_review_at;
                    """,
                    (word_id, stage, next_iso, stage, stage, stage, float(due_offset_days), now_iso, now_iso),
                )
                added_cnt += 1

            conn_user.commit()
        finally:
            conn_dict.close()
            conn_user.close()

        if interactive:
            QMessageBox.information(
                self,
                "Hoàn tất",
                f"Đã nạp {added_cnt} từ vựng mẫu vào cả 5 Memory Stages!\n"
                "Bạn có thể về Dashboard để kiểm tra tiến trình 5 cấp độ và bắt đầu ôn tập.",
            )
        self.settings_changed.emit()
