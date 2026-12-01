"""Tải và phát giọng đọc cho phiên ôn, tra từ và danh sách từ."""

from pathlib import Path
from threading import Event

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Qt, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer
from PySide6.QtWidgets import QLabel, QWidget, QPushButton, QHBoxLayout, QVBoxLayout
from shiboken6 import isValid

from app import tts


class AudioLoadSignals(QObject):
    finished = Signal(int, object, str)


class AudioLoader(QRunnable):
    def __init__(self, request_id: int, word: str, rejected_path: Path | None, cancelled: Event):
        super().__init__()
        self.signals = AudioLoadSignals()
        self.request_id = request_id
        self.word = word
        self.rejected_path = rejected_path
        self.cancelled = cancelled

    def run(self) -> None:
        if self.cancelled.is_set():
            return

        try:
            path = tts.ensure_audio_file(self.word, self.rejected_path)
            message = ""
        except Exception:
            path = None
            message = "Chưa tạo được âm thanh. Kiểm tra mạng hoặc giọng tiếng Anh của Windows."

        if not self.cancelled.is_set():
            try:
                self.signals.finished.emit(self.request_id, path, message)
            except RuntimeError:
                # Qt có thể hủy đối tượng tín hiệu khi ứng dụng đang thoát.
                if isValid(self.signals):
                    raise


class AudioPlayback(QObject):
    changed = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.word = ""
        self._request_id = 0
        self._cancelled = Event()
        self._slow = False
        self._path = None
        self._repaired = False
        self.state = "idle"

        self.devices = QMediaDevices(self)
        self.output = QAudioOutput(self)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.output)
        self.player.positionChanged.connect(self._on_position_changed)
        self.player.errorOccurred.connect(self._on_player_error)
        self.devices.audioOutputsChanged.connect(self._on_devices_changed)

        self._playback_timeout = QTimer(self)
        self._playback_timeout.setSingleShot(True)
        self._playback_timeout.setInterval(5000)
        self._playback_timeout.timeout.connect(self._on_playback_timeout)

    def set_word(self, word: str) -> None:
        self.stop()
        self.word = word

    def _set_state(self, state: str, message: str = "") -> None:
        self.state = state
        self.changed.emit(state, message)

    def _clear_source(self) -> None:
        self._path = None
        self._playback_timeout.stop()
        self.player.stop()
        self.player.setSource(QUrl())

    def _cancel_request(self) -> None:
        self._cancelled.set()
        self._request_id += 1
        self._cancelled = Event()

    def stop(self) -> None:
        self._cancel_request()
        self._clear_source()
        self._set_state("idle")

    def play(self, slow: bool = False) -> None:
        if not self.word:
            return

        self._slow = slow
        if self.state == "loading":
            if self._path is not None:
                self.player.setPlaybackRate(0.7 if slow else 1.0)
            return

        self._cancel_request()
        self._clear_source()
        if not self._select_output():
            self._fail("Chưa có thiết bị phát âm thanh. Kết nối loa hoặc tai nghe rồi thử lại.")
            return

        self._repaired = False
        self._load()

    def _load(self, rejected: Path | None = None) -> None:
        self._set_state("loading", "Đang tải phát âm…")
        worker = AudioLoader(self._request_id, self.word, rejected, self._cancelled)
        worker.signals.finished.connect(self._on_loaded, Qt.ConnectionType.QueuedConnection)
        QThreadPool.globalInstance().start(worker)

    def _select_output(self) -> bool:
        default = QMediaDevices.defaultAudioOutput()
        if default.isNull():
            return False
        self.output.setDevice(default)
        return True

    def _on_loaded(self, request_id: int, path: Path | None, message: str) -> None:
        if request_id != self._request_id or self.state != "loading":
            return
        if path is None:
            self._fail(message)
            return
        if not self._select_output():
            self._fail("Thiết bị phát âm thanh đã ngắt kết nối.")
            return

        self._path = path
        self.player.setPlaybackRate(0.7 if self._slow else 1.0)
        self._playback_timeout.start()
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        if self._path == path:
            self.player.play()

    def _on_position_changed(self, position: int) -> None:
        if position > 0 and self._path is not None and self.state == "loading":
            self._playback_timeout.stop()
            self._set_state("ready")

    def _on_player_error(self, error, message: str) -> None:
        rejected = self._path
        if rejected is None:
            return
        if not self._repaired and error in (QMediaPlayer.Error.FormatError, QMediaPlayer.Error.ResourceError):
            self._repaired = True
            self._clear_source()
            self._load(rejected)
        else:
            self._fail("Không phát được âm thanh. Kiểm tra thiết bị phát rồi thử lại.")

    def _on_devices_changed(self) -> None:
        default = QMediaDevices.defaultAudioOutput()
        if self._path is not None and (default.isNull() or self.output.device().id() != default.id()):
            self._fail("Thiết bị phát âm thanh đã thay đổi. Hãy thử phát lại.")

    def _on_playback_timeout(self) -> None:
        self._fail("Âm thanh chưa phát được. Kiểm tra loa hoặc tai nghe rồi thử lại.")

    def _fail(self, message: str) -> None:
        self._cancel_request()
        self._clear_source()
        self._set_state("error", message)


class AudioButton(QPushButton):
    def __init__(self, word: str = "", text: str = " 🔊 Phát âm", parent=None):
        super().__init__(text, parent)
        self.word = word
        self._original_text = text
        self._playback = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(self.play)
        self._apply_style()

    def set_word(self, word: str) -> None:
        self.word = word
        if self._playback is not None:
            self._playback.set_word(word)

    def hideEvent(self, event) -> None:
        if self._playback is not None:
            self._playback.stop()
        super().hideEvent(event)

    def play(self) -> None:
        if self._playback is None:
            self._playback = AudioPlayback(self)
            self._playback.changed.connect(self._on_status)
            self._playback.set_word(self.word)
        self._playback.play()

    def _on_status(self, state: str, message: str) -> None:
        self.setToolTip(message)
        self.setText({
            "loading": "Đang tải…",
            "error": "Thử phát lại",
        }.get(state, self._original_text))

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QPushButton {
                background-color: #FFFFFF;
                color: #334155;
                border: 1.5px solid #E2E8F0;
                border-radius: 8px;
                padding: 6px 14px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover, QPushButton:focus {
                background-color: #F8FAFC;
                border-color: #059669;
                color: #0F172A;
            }
            QPushButton:pressed {
                background-color: #ECFDF5;
            }
            QPushButton:disabled {
                background-color: #F8FAFC;
                color: #94A3B8;
                border-color: #E2E8F0;
            }
            """
        )


class StudyAudioControls(QWidget):
    changed = Signal(str, str)

    def __init__(self, word: str = "", parent=None):
        super().__init__(parent)
        self.playback = AudioPlayback(self)
        self.playback.changed.connect(self.changed)
        self.playback.set_word(word)
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        layout = QHBoxLayout()
        outer.addLayout(layout)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignCenter)

        # Nút phát âm chuẩn 🔊
        self.normal_btn = QPushButton("🔊 Chuẩn")
        self.normal_btn.setToolTip("Phát âm chuẩn (Tốc độ 1.0x)")
        self.normal_btn.setFixedHeight(34)
        self.normal_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.normal_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #FFFFFF;
                border: 1.5px solid #E2E8F0;
                border-radius: 17px;
                color: #334155;
                font-size: 13px;
                font-weight: 600;
                padding: 0px 14px;
            }
            QPushButton:hover, QPushButton:focus {
                background-color: #F8FAFC;
                border-color: #059669;
                color: #0F172A;
            }
            QPushButton:pressed {
                background-color: #ECFDF5;
                border-color: #059669;
            }
            QPushButton:disabled {
                background-color: #F8FAFC;
                border-color: #E2E8F0;
                color: #94A3B8;
            }
            """
        )
        self.normal_btn.clicked.connect(lambda: self.play(slow=False))
        layout.addWidget(self.normal_btn)

        # Nút phát âm chậm 🐌
        self.slow_btn = QPushButton("🐌 Chậm")
        self.slow_btn.setToolTip("Phát âm chậm rõ từng âm (Tốc độ 0.7x)")
        self.slow_btn.setFixedHeight(34)
        self.slow_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.slow_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #FFFFFF;
                border: 1.5px solid #E2E8F0;
                border-radius: 17px;
                color: #64748B;
                font-size: 13px;
                font-weight: 600;
                padding: 0px 14px;
            }
            QPushButton:hover, QPushButton:focus {
                background-color: #F8FAFC;
                border-color: #B45309;
                color: #0F172A;
            }
            QPushButton:pressed {
                background-color: #FFFBEB;
                border-color: #D97706;
            }
            QPushButton:disabled {
                background-color: #F8FAFC;
                border-color: #E2E8F0;
                color: #94A3B8;
            }
            """
        )
        self.slow_btn.clicked.connect(lambda: self.play(slow=True))
        layout.addWidget(self.slow_btn)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #475569; font-size: 13px;")
        outer.addWidget(self.status_label)
        self.status_label.hide()
        self.changed.connect(self._on_status)

    def set_word(self, word: str) -> None:
        self.playback.set_word(word)

    def play(self, slow: bool = False) -> None:
        self.playback.play(slow)

    def stop(self) -> None:
        self.playback.stop()

    def _on_status(self, state: str, message: str) -> None:
        self.status_label.setText(message)
        self.status_label.setVisible(bool(message))
