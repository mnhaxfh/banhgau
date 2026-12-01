"""Kiểm thử luồng ôn PySide6 bằng chuột, phím và thiết bị âm thanh giả lập."""

import os
import sys
import threading
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_LOGGING_RULES", "qt.multimedia*=false")

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from app import notebook, settings, tts
from app.models import QuestionType
from app.ui.main_window import MainWindow
from app.ui.theme import COLOR_DANGER_LIGHT, COLOR_DANGER_TEXT
from app.ui.widgets.audio_button import AudioPlayback, AudioButton
from scripts.test_all_features import FixedClock, IsolatedDataTest


class ReviewUITests(IsolatedDataTest):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        super().setUp()
        self.enterContext(patch("app.ui.main_window.datetime", FixedClock))
        settings.save_settings({"auto_play_audio": False})
        self.window = MainWindow()
        self.addCleanup(self.window.close)
        self.window.show()
        self.window.activateWindow()
        QTest.qWait(30)
        self.review = self.window.review_view

    def click(self, button):
        self.assertTrue(button.isVisible())
        self.assertTrue(button.isEnabled())
        QTest.mouseClick(button, Qt.LeftButton)
        self.application.processEvents()

    def test_all_stages_through_main_window(self):
        image_dir = self.data / "images"
        image_dir.mkdir()
        image = QImage(320, 320, QImage.Format_RGB32)
        image.fill(Qt.GlobalColor.darkGreen)
        self.assertTrue(image.save(str(image_dir / "apple.png")))
        self.window.resize(960, 620)
        self.add_word("apple", "quả táo", 1)
        self.add_word("make up", "bịa ra", 2)
        self.add_word("adolescence", "tuổi dậy thì", 3)
        self.add_word("prospect", "triển vọng", 4)
        self.add_word("genuine", "chân thật", 5)
        self.add_word("late", "muộn", 1, (FixedClock.value + timedelta(days=1)).isoformat())

        self.window._refresh_review_status()
        self.click(self.window.dashboard_view.start_btn)
        review = self.review
        self.assertEqual(review.session_mgr.total_initial, 5)
        self.assertEqual(review.current_question.question_type, QuestionType.FLASHCARD)
        self.assertFalse(review.meaning_label.isVisible())
        self.assertFalse(review.image_label.isVisible())
        QTest.keyClick(review.primary_btn, Qt.Key_Space)
        self.assertTrue(review.meaning_label.isVisible())
        self.assertTrue(review.example_label.isVisible())
        self.assertFalse(review.image_label.pixmap().isNull())
        self.assertTrue(review.image_label.isVisible())
        self.assertEqual(review.secondary_btn.text(), "Chưa nhớ")
        self.click(review.primary_btn)
        self.click(review.primary_btn)

        self.assertEqual(review.current_question.question_type, QuestionType.TYPING)
        self.assertEqual(review.word_label.text(), "bịa ra")
        self.assertEqual(review.phonetic_label.text(), "M _ _ _   _ _")
        self.assertFalse(review.primary_btn.isEnabled())
        QTest.keyClicks(review.typing_input, "...")
        QTest.keyClick(review.typing_input, Qt.Key_Return)
        self.assertEqual(review.state, "question")
        review.typing_input.clear()
        QTest.keyClicks(review.typing_input, "Make   up")
        QTest.keyClick(review.typing_input, Qt.Key_Return)
        self.assertEqual(review.state, "feedback")
        self.click(review.primary_btn)

        self.assertEqual(review.current_question.question_type, QuestionType.LISTENING)
        self.assertEqual(len(review.choice_buttons), 4)
        self.assertTrue(all(not button.isEnabled() for button in review.choice_buttons))
        self.assertFalse(review.image_label.isVisible())
        index = review.current_question.options.index("adolescence")
        key = getattr(Qt, f"Key_{index + 1}")
        QTest.keyClick(review.audio_controls.normal_btn, key)
        self.assertEqual(review.state, "question")
        with patch.object(
            review.audio_controls, "play",
            side_effect=lambda slow=False: review.audio_controls.changed.emit("ready", ""),
        ) as play:
            self.click(review.audio_controls.slow_btn)
            play.assert_called_once_with(slow=True)
        QTest.keyClick(review.audio_controls.slow_btn, key)
        self.assertEqual(review.state, "feedback")
        QTest.keyClick(review.primary_btn, key)
        self.assertEqual(review.session_mgr.reviewed_count, 3)
        self.click(review.primary_btn)

        self.assertEqual(review.current_question.question_type, QuestionType.CONTEXT)
        self.assertIn("______", review.word_label.text())
        self.assertFalse(review.image_label.isVisible())
        for width, height in ((960, 620), (1366, 768), (1440, 900), (1920, 1080)):
            self.window.resize(width, height)
            self.application.processEvents()
            self.assertLessEqual(review.center_column.width(), 560)
            self.assertEqual(review.scroll_area.horizontalScrollBar().maximum(), 0)
            self.assertGreater(review.typing_input.width(), 0)
        QTest.keyClicks(review.typing_input, "prospects")
        self.click(review.primary_btn)
        self.assertEqual(review.fb_status_label.text(), "Chính xác!")
        self.click(review.primary_btn)

        self.assertEqual(review.current_question.question_type, QuestionType.ACTIVE_RECALL)
        self.assertEqual(review.word_label.text(), "chân thật")
        self.assertEqual(review.phonetic_label.text(), "")
        self.assertFalse(review.audio_controls.isVisible())
        self.assertFalse(review.example_label.isVisible())
        QTest.keyClicks(review.typing_input, "genuine")
        self.click(review.primary_btn)
        self.click(review.primary_btn)
        self.assertEqual(review.state, "complete")
        self.assertFalse(review.practice_again_btn.isVisible())
        self.assertIn("Lần ôn tiếp theo", review.next_review_label.text())
        self.assertEqual(len(self.history()), 5)
        self.click(review.done_btn)
        self.assertIs(self.window.stack.currentWidget(), self.window.review_hub_view)
        self.assertFalse(self.window.review_hub_view.start_btn.isVisible())

    def test_audio_error_retry_skip_and_no_distractors(self):
        vocab = self.add_word("adolescence", "tuổi dậy thì", 3)
        self.window.switch_view("review")
        self.click(self.window.review_hub_view.start_btn)
        review = self.review
        self.assertEqual(review.choice_buttons, [])
        self.assertIn("Chưa có đủ từ", review.phonetic_label.text())
        self.click(review.secondary_btn)
        self.assertEqual(review.session_mgr.get_summary().skipped_count, 1)
        self.assertFalse(review.practice_again_btn.isVisible())
        self.assertEqual(notebook.get_user_vocabulary_by_id(vocab.id), vocab)

        self.seed_dictionary("adolescence", "pear")
        self.click(review.done_btn)
        self.click(self.window.review_hub_view.start_btn)
        self.assertEqual(len(review.choice_buttons), 2)
        playback = review.audio_controls.playback
        with patch.object(playback, "_select_output", return_value=False):
            self.click(review.audio_controls.normal_btn)
            self.assertIn("thiết bị phát", review.audio_controls.status_label.text())
            self.assertTrue(review.primary_btn.isVisible())
            self.click(review.primary_btn)
            self.assertTrue(all(not btn.isEnabled() for btn in review.choice_buttons))
            self.click(review.secondary_btn)
        self.assertEqual(review.state, "complete")
        self.assertEqual(self.history(), [])
        self.assertEqual(notebook.get_user_vocabulary_by_id(vocab.id), vocab)

    def test_stage_filter_exit_and_reopen(self):
        future = (FixedClock.value + timedelta(days=1)).isoformat()
        self.add_word("apple", "táo")
        self.add_word("pear", "lê", 2)
        self.add_word("banana", "chuối", 2, future)
        self.window.switch_view("review")
        self.click(self.window.review_hub_view.stage_review_buttons[2])
        review = self.review
        self.assertEqual(review.session_mgr.total_initial, 1)
        self.assertEqual(review.current_question.vocab.word, "pear")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.No):
            QTest.keyClick(review.typing_input, Qt.Key_Escape)
            self.assertEqual(review.state, "question")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            QTest.keyClick(review.typing_input, Qt.Key_Escape)
        self.assertEqual(self.history(), [])
        self.assertIs(self.window.stack.currentWidget(), self.window.review_hub_view)
        self.click(self.window.review_hub_view.stage_review_buttons[2])
        QTest.keyClicks(review.typing_input, "wrong")
        self.click(review.primary_btn)
        self.assertTrue(review.fb_status_label.isVisible())
        self.assertEqual(review.fb_status_label.text(), "Chưa đúng\nĐáp án đúng: pear")
        self.assertIn(f"color: {COLOR_DANGER_TEXT};", review.fb_status_label.styleSheet())
        self.assertIn(f"background-color: {COLOR_DANGER_LIGHT};", review.fb_status_label.styleSheet())
        self.click(review.primary_btn)
        self.assertEqual(len(self.history()), 1)
        self.assertFalse(review.practice_again_btn.isVisible())
        self.assertIn("Lần ôn tiếp theo", review.next_review_label.text())
        self.click(review.done_btn)
        self.click(self.window.review_hub_view.stage_review_buttons[2])
        self.assertIs(self.window.stack.currentWidget(), self.window.stage_view)
        self.assertFalse(self.window.stage_view.review_stage_btn.isVisible())
        self.assertIn("Lần ôn tiếp theo", self.window.stage_view.review_status.text())

    def test_forgotten_card_rechecks_schedule(self):
        self.add_word()
        self.window._refresh_review_status()
        self.click(self.window.dashboard_view.start_btn)
        self.click(self.review.primary_btn)
        self.click(self.review.secondary_btn)
        self.assertTrue(self.review.feedback_widget.isVisible())
        self.assertIn("Duy trì mốc 1", self.review.fb_stage_change_label.text())
        self.click(self.review.primary_btn)
        self.assertEqual(self.review.session_mgr.get_summary().wrong_count, 1)
        self.assertFalse(self.review.practice_again_btn.isVisible())
        self.assertEqual(notebook.get_due_user_vocabularies(), [])
        self.assertEqual(notebook.get_next_review_at(), FixedClock.value + timedelta(minutes=10))

    def test_second_audio_request_ignores_stale_worker(self):
        playback = AudioPlayback(self.window)
        release_first = threading.Event()
        release_second = threading.Event()
        started = {name: threading.Event() for name in ("first", "second")}

        def failing_load(word, rejected):
            started[word].set()
            release = release_first if word == "first" else release_second
            release.wait(3)
            raise OSError(word)

        with patch.object(playback, "_select_output", return_value=True), patch.object(
            tts, "ensure_audio_file", side_effect=failing_load
        ) as load:
            try:
                playback.set_word("first")
                playback.play()
                self.assertTrue(started["first"].wait(2))
                playback.set_word("second")
                playback.play()
                self.assertTrue(started["second"].wait(2))
                release_first.set()
                QTest.qWait(100)
                self.assertEqual(playback.state, "loading")
                playback.play(slow=True)
                self.assertEqual(load.call_count, 2)
                release_second.set()
                self.assertTrue(QThreadPool.globalInstance().waitForDone(4000))
                self.application.processEvents()
                self.assertEqual(playback.state, "error")
                playback.stop()
                self.assertEqual(playback.state, "idle")
            finally:
                release_first.set()
                release_second.set()
                QThreadPool.globalInstance().waitForDone(4000)

    def test_exit_cancels_outstanding_audio(self):
        self.add_word("apple", "táo")
        settings.save_settings({"auto_play_audio": True})
        self.window._refresh_review_status()
        started = threading.Event()
        release = threading.Event()

        def delayed_audio(word, rejected):
            started.set()
            release.wait(3)
            raise OSError(word)

        playback = self.review.audio_controls.playback
        with patch.object(playback, "_select_output", return_value=True), patch.object(
            tts, "ensure_audio_file", side_effect=delayed_audio
        ), patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            try:
                self.click(self.window.dashboard_view.start_btn)
                self.assertTrue(started.wait(2))
                self.click(self.review.top_bar.exit_btn)
                release.set()
                self.assertTrue(QThreadPool.globalInstance().waitForDone(4000))
                self.application.processEvents()
                self.assertEqual(playback.state, "idle")
                self.assertIs(self.window.stack.currentWidget(), self.window.review_hub_view)
                self.assertEqual(self.history(), [])
            finally:
                release.set()
                QThreadPool.globalInstance().waitForDone(4000)

    def test_continue_refreshes_due_queue(self):
        self.add_word("apple", "táo", 1)
        target = FixedClock.value + timedelta(seconds=1)
        self.add_word("pear", "lê", 2, target.isoformat())
        self.window._refresh_review_status()
        self.click(self.window.dashboard_view.start_btn)
        self.click(self.review.primary_btn)
        self.click(self.review.primary_btn)
        self.click(self.review.primary_btn)
        self.assertFalse(self.review.practice_again_btn.isVisible())
        FixedClock.value = target
        self.window._due_timer.start(1)
        QTest.qWait(30)
        self.click(self.review.practice_again_btn)
        self.assertEqual(self.review.current_question.vocab.word, "pear")
        self.assertEqual(self.review.session_mgr.get_summary().skipped_count, 0)

    def test_dictionary_audio_button_restores_custom_text(self):
        button = AudioButton("apple", "Thử phát âm", self.window)
        with patch.object(AudioPlayback, "_select_output", return_value=False):
            button.play()
        self.assertEqual(button.text(), "Thử phát lại")
        button.set_word("pear")
        self.assertEqual(button.text(), "Thử phát âm")


if __name__ == "__main__":
    unittest.main(verbosity=2)
