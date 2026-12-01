"""Tạo âm thanh tiếng Anh ngoài luồng giao diện và lưu cache trên đĩa."""

import asyncio
import hashlib
import os
import re
import subprocess
import tempfile
import threading
import wave
from pathlib import Path, PureWindowsPath

from app.database import DATA_DIR


AUDIO_DIR = DATA_DIR / "audio_cache"
READ_ONLY_AUDIO_DIR: Path | None = None
VOICE = "en-US-AriaNeural"
EDGE_TIMEOUT = 5
WINDOWS_TIMEOUT = 8
_CACHE_LOCKS = [threading.Lock() for _ in range(32)]

_WINDOWS_SPEECH = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$speaker = [System.Speech.Synthesis.SpeechSynthesizer]::new()
try {
    $voice = $speaker.GetInstalledVoices() |
        Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like 'en-*' } |
        Select-Object -First 1
    if ($null -eq $voice) { throw 'No English speech voice installed.' }
    $speaker.SelectVoice($voice.VoiceInfo.Name)
    $speaker.SetOutputToWaveFile($env:BANHGAU_SPEECH_FILE)
    $speaker.Speak($env:BANHGAU_SPEECH_TEXT)
    $speaker.SetOutputToNull()
} finally {
    $speaker.Dispose()
}
"""


async def _generate_with_edge_tts(word: str, out_path: Path) -> None:
    import edge_tts

    await asyncio.wait_for(edge_tts.Communicate(word, VOICE).save(str(out_path)), EDGE_TIMEOUT)


def _generate_with_windows_speech(word: str, out_path: Path) -> None:
    if os.name != "nt":
        raise RuntimeError("Windows speech is unavailable on this host")
    env = dict(os.environ, BANHGAU_SPEECH_FILE=str(out_path), BANHGAU_SPEECH_TEXT=word)
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _WINDOWS_SPEECH],
        env=env,
        capture_output=True,
        timeout=WINDOWS_TIMEOUT,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _is_valid_audio(path: Path) -> bool:
    try:
        if path.stat().st_size <= 44:
            return False
        if path.suffix == ".wav":
            with wave.open(str(path), "rb") as audio:
                return audio.getnframes() > 0 and bool(audio.readframes(1))
        with path.open("rb") as audio:
            header = audio.read(3)
        return header.startswith(b"ID3") or (
            len(header) >= 2 and header[0] == 255 and header[1] & 0xE0 == 0xE0
        )
    except (OSError, EOFError, wave.Error):
        return False


def _publish_audio(word: str, path: Path, generate) -> Path:
    with tempfile.NamedTemporaryFile(dir=AUDIO_DIR, suffix=path.suffix, delete=False) as file:
        temporary = Path(file.name)

    try:
        generate(word, temporary)
        if not _is_valid_audio(temporary):
            raise RuntimeError("Tệp âm thanh không hợp lệ.")
        temporary.replace(path)
        return path
    finally:
        temporary.unlink(missing_ok=True)


def ensure_audio_file(word: str, rejected_path: Path | None = None) -> Path:
    word = " ".join(word.split())
    if not word:
        raise ValueError("Thiếu từ cần phát âm.")

    digest = hashlib.sha256(word.casefold().encode("utf-8")).hexdigest()
    legacy_stem = word.lower().replace(" ", "_")
    legacy_name = None
    is_reserved = getattr(os.path, "isreserved", None)
    reserved = is_reserved(legacy_stem) if is_reserved else PureWindowsPath(legacy_stem).is_reserved()
    if (
        re.fullmatch(r"[a-z0-9_'-]{1,100}", legacy_stem)
        and "_" not in word
        and not reserved
    ):
        legacy_name = legacy_stem

    name = f"speech-{digest}"
    with _CACHE_LOCKS[int(digest[:2], 16) % len(_CACHE_LOCKS)]:
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        for directory in (AUDIO_DIR, READ_ONLY_AUDIO_DIR):
            if directory is None:
                continue
            for stem in (name, legacy_name):
                if stem is None:
                    continue
                for extension in (".mp3", ".wav"):
                    path = directory / f"{stem}{extension}"
                    if path != rejected_path and _is_valid_audio(path):
                        return path

        try:
            return _publish_audio(
                word, AUDIO_DIR / f"{name}.mp3",
                lambda text, path: asyncio.run(_generate_with_edge_tts(text, path)),
            )
        except Exception:
            return _publish_audio(
                word, AUDIO_DIR / f"{name}.wav", _generate_with_windows_speech
            )
