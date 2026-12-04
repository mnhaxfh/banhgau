"""Kiểm thử lịch ôn, dữ liệu cũ và bộ nhớ đệm âm thanh trên dữ liệu tạm."""

import sys
import tempfile
import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import database, dictionary, notebook, settings, srs, stats, tts
from app.dictionary import DictEntry
from app.models import QuestionType
from app.review_engine import ReviewEngine, ReviewSessionManager, evaluate_typing_answer


class FixedClock(datetime):
    value = datetime(2026, 11, 27, 14, 5, 0)

    @classmethod
    def now(cls, tz=None):
        return cls.value if tz is None else cls.value.astimezone(tz)


class IsolatedDataTest(unittest.TestCase):
    def setUp(self):
        workspace = self.enterContext(tempfile.TemporaryDirectory(prefix="banhgau-test-"))
        self.data = Path(workspace)
        self.enterContext(patch.multiple(
            database,
            DATA_DIR=self.data,
            USER_DB_PATH=self.data / "user.db",
            DICTIONARY_DB_PATH=self.data / "dictionary.db",
        ))
        self.enterContext(patch.object(settings, "DATA_DIR", self.data))
        self.enterContext(patch.object(settings, "SETTINGS_FILE", self.data / "settings.json"))
        self.enterContext(patch.object(tts, "AUDIO_DIR", self.data / "audio"))
        self.enterContext(patch.object(notebook, "datetime", FixedClock))
        FixedClock.value = datetime(2026, 11, 27, 14, 5, 0)
        database.init_all()

    def add_word(self, word="apple", meaning="quả táo", stage=1, due=None):
        self.assertTrue(notebook.add_word(DictEntry(word, "", "n", meaning)))
        vocab = notebook.get_user_vocabularies(search_query=word)[0]
        if stage != 1 or due is not None:
            with closing(database.get_user_connection()) as conn, conn:
                conn.execute(
                    "UPDATE user_vocabulary SET stage = ?, next_review_at = ? WHERE id = ?",
                    (stage, due or vocab.next_review_at, vocab.id),
                )
            vocab = notebook.get_user_vocabulary_by_id(vocab.id)
        return vocab

    def history(self):
        with closing(database.get_user_connection()) as conn:
            return conn.execute("SELECT * FROM review_history ORDER BY id").fetchall()

    def seed_dictionary(self, *words):
        with closing(database.get_dictionary_connection()) as conn, conn:
            conn.executemany(
                "INSERT INTO dictionary(word, phonetic, pos, meaning_vi) VALUES (?, '', 'n', 'nghĩa')",
                [(word,) for word in words],
            )


class ReviewTests(IsolatedDataTest):
    def test_web_settings_import_and_reschedule_pending_reviews(self):
        self.enterContext(patch.object(settings, "WEB_SQLITE_SETTINGS", False))
        legacy = {"stage_1_interval_min": 6, "stage_2_interval_days": 4, "theme": "dark"}
        settings.save_settings(legacy)
        settings.initialize_web_sqlite_settings()
        self.assertEqual(settings.stage_intervals(settings.load_settings())[:2], [
            {"value": 6, "unit": "minute"}, {"value": 4, "unit": "day"},
        ])

        apple = notebook.submit_vocab_review(self.add_word().id, True, "flashcard")
        next_day = apple.next_review_at
        ungraded = self.add_word("orange", stage=2, due=next_day)
        due = self.add_word("pear", stage=2, due=apple.last_review_at)
        with closing(database.get_user_connection()) as conn, conn:
            conn.execute("UPDATE user_vocabulary SET last_review_at = ? WHERE id = ?", (apple.last_review_at, due.id))

        FixedClock.value += timedelta(minutes=2)
        with closing(database.get_user_connection()) as conn, conn:
            settings.lock_schedule(conn)
            preferences = settings.load_settings(conn)
            intervals = settings.stage_intervals(preferences)
            intervals[1] = {"value": 1, "unit": "minute"}
            intervals[2] = {"value": 2, "unit": "hour"}
            settings.save_settings({**preferences, "stage_intervals": intervals}, conn)
            notebook.reschedule_pending_reviews(conn, {2: srs.as_timedelta(intervals[1])}, FixedClock.value)

        settings.initialize_web_sqlite_settings()
        self.assertEqual(settings.load_settings()["stage_intervals"], intervals)
        self.assertEqual(settings.load_settings()["theme"], "dark")
        self.assertEqual(notebook.get_user_vocabulary_by_id(ungraded.id).next_review_at, next_day)
        self.assertEqual(notebook.get_user_vocabulary_by_id(due.id).next_review_at, due.next_review_at)
        updated = notebook.get_user_vocabulary_by_id(apple.id)
        self.assertTrue(srs.is_due(updated.next_review_at, FixedClock.value))
        self.assertEqual(updated.next_review_at, (FixedClock.value - timedelta(minutes=1)).isoformat(timespec="seconds"))
        self.assertEqual((updated.stage, updated.review_count, len(self.history())), (2, 1, 1))
        updated = notebook.submit_vocab_review(apple.id, True, "typing")
        self.assertEqual(updated.next_review_at, (FixedClock.value + timedelta(hours=2)).isoformat(timespec="seconds"))

    def test_full_journey_and_due_boundary(self):
        self.seed_dictionary("apple", "apricot", "pear", "orange")
        self.assertEqual(dictionary.search_word("apple")[0].word, "apple")
        vocab = self.add_word()
        types = [
            QuestionType.FLASHCARD, QuestionType.TYPING, QuestionType.LISTENING,
            QuestionType.CONTEXT, QuestionType.ACTIVE_RECALL,
        ]
        for stage, expected_type in enumerate(types, 1):
            with self.subTest(stage=stage):
                due = notebook.get_due_user_vocabularies()
                self.assertEqual([(v.id, v.stage) for v in due], [(vocab.id, stage)])
                session = ReviewSessionManager(due)
                question = session.next_question()
                self.assertEqual(question.question_type, expected_type)
                if stage == 3:
                    self.assertCountEqual(question.options, ["apple", "apricot", "pear", "orange"])
                answer = "remembered" if stage == 1 else "APPLE!"
                correct, updated = session.evaluate_current(answer)
                self.assertTrue(correct)
                next_stage = min(stage + 1, 5)
                self.assertEqual(updated.stage, next_stage)
                self.assertEqual(session.evaluate_current(answer), (False, None))
                self.assertEqual(session.get_summary().reviewed_count, 1)
                next_at = datetime.fromisoformat(updated.next_review_at)
                self.assertEqual(next_at, FixedClock.value + srs.DEFAULT_STAGE_INTERVALS[next_stage])
                self.assertEqual(notebook.get_next_review_at(), next_at)
                FixedClock.value = next_at - timedelta(seconds=1)
                self.assertEqual(notebook.get_due_user_vocabularies(), [])
                FixedClock.value = next_at
        self.assertEqual([row["question_type"] for row in self.history()], [q.value for q in types])
        self.assertEqual(stats.get_overall_stats().total_reviews_count, 5)

    def test_default_srs_transitions(self):
        for stage in range(1, 6):
            for policy in ("step_down", "reset"):
                for correct in (True, False):
                    with self.subTest(stage=stage, policy=policy, correct=correct):
                        if correct:
                            target = min(5, stage + 1)
                        else:
                            target = max(1, stage - 1) if policy == "step_down" else 1
                        result = srs.calculate_review_update(
                            stage, correct, current_streak=2, downgrade_policy=policy, now=FixedClock.value
                        )
                        self.assertEqual(result.new_stage, target)
                        self.assertEqual(result.new_streak, 3 if correct else 0)
                        self.assertEqual(
                            datetime.fromisoformat(result.next_review_at),
                            FixedClock.value + srs.DEFAULT_STAGE_INTERVALS[target],
                        )

    def test_custom_schedule_and_stale_submission(self):
        vocab = self.add_word()
        settings.save_settings({"stage_1_interval_min": 6, "stage_2_interval_days": 4})
        first = ReviewSessionManager([vocab])
        second = ReviewSessionManager([vocab])
        first.next_question()
        second.next_question()
        is_correct, updated = first.evaluate_current("remembered")
        self.assertTrue(is_correct)
        self.assertEqual(datetime.fromisoformat(updated.next_review_at), FixedClock.value + timedelta(days=4))
        self.assertEqual(second.evaluate_current("forgotten"), (False, None))
        self.assertEqual(second.get_summary().skipped_count, 1)
        self.assertEqual(len(self.history()), 1)
        future = ReviewSessionManager([updated])
        future.next_question()
        self.assertEqual(future.evaluate_current("apple"), (False, None))
        self.assertEqual(len(self.history()), 1)
        FixedClock.value += timedelta(days=4)
        retry = ReviewSessionManager(notebook.get_due_user_vocabularies(), "reset")
        retry.next_question()
        correct, updated = retry.evaluate_current("orange")
        self.assertFalse(correct)
        self.assertEqual(updated.stage, 1)
        self.assertEqual(datetime.fromisoformat(updated.next_review_at), FixedClock.value + timedelta(minutes=6))

    def test_context_fallback_and_multiword_input(self):
        exercise = ReviewEngine.generate_question(self.add_word("prospect", "triển vọng", 4))
        self.assertEqual(exercise.prompt.count("______"), 1)
        self.assertEqual(exercise.correct_answer, "prospects")
        vocab = self.add_word("make up", "bịa ra", 4)
        exercise = ReviewEngine.generate_question(vocab)
        self.assertEqual(exercise.prompt, "bịa ra")
        self.assertIn("Chưa có câu ví dụ", exercise.prompt_sub)
        self.assertTrue(evaluate_typing_answer("make up", "  Make   UP! "))
        self.assertFalse(evaluate_typing_answer("make up", " ... "))
        self.assertTrue(evaluate_typing_answer("don't", "DON’T"))
        session = ReviewSessionManager([vocab])
        session.next_question()
        self.assertEqual(session.evaluate_current("   "), (False, None))
        self.assertEqual(len(self.history()), 0)
        self.assertTrue(session.evaluate_current("make up")[0])

    def test_listening_excludes_duplicate_spelling_and_known_homophones(self):
        vocab = self.add_word("pear", "lê", 3)
        vocab.phonetic = "/peə/"
        with closing(database.get_dictionary_connection()) as conn, conn:
            conn.executemany(
                "INSERT INTO dictionary(word, phonetic, pos, meaning_vi) VALUES (?, ?, '', '')",
                [("pear!", ""), ("Pear", ""), ("pair", "peə"), ("apple", "")],
            )
        question = ReviewEngine.generate_question(vocab)
        self.assertCountEqual(question.options, ["pear", "apple"])

    def test_legacy_migration_keeps_review_state_and_honors_space_dates(self):
        vocab = self.add_word("pear", "lê", 5, "2026-11-27 14:05:01")
        with closing(database.get_user_connection()) as conn, conn:
            conn.execute(
                "INSERT INTO notebook(word, meaning_vi, level, added_date, next_review_date) VALUES (?, ?, ?, ?, ?)",
                ("orange", "cam", 2, "2026-11-01", "2026-11-27"),
            )
        database.init_user_db()
        database.init_user_db()
        self.assertEqual(notebook.get_user_vocabulary_by_id(vocab.id), vocab)
        self.assertEqual([v.word for v in notebook.get_due_user_vocabularies(stage=3)], ["orange"])
        self.assertEqual(notebook.get_due_user_vocabularies(stage=5), [])
        self.assertEqual(notebook.get_stage_due_counts()[5], 0)
        self.assertEqual(notebook.get_next_review_at(5), FixedClock.value + timedelta(seconds=1))
        FixedClock.value += timedelta(seconds=1)
        self.assertEqual([v.word for v in notebook.get_due_user_vocabularies(stage=5)], ["pear"])


def write_wav(path):
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 8_000, 0, "NONE", "not compressed"))
        audio.writeframes(b"\x01\x00" * 800)


class AudioCacheTests(IsolatedDataTest):
    def test_fallback_repairs_invalid_cache_and_reuses_result(self):
        tts.AUDIO_DIR.mkdir()
        (tts.AUDIO_DIR / "apple.mp3").write_bytes(b"partial response")
        with patch.object(tts, "_generate_with_edge_tts", side_effect=OSError("no network")), patch.object(
            tts, "_generate_with_windows_speech", side_effect=lambda word, path: write_wav(path)
        ) as offline:
            with ThreadPoolExecutor(max_workers=2) as pool:
                paths = list(pool.map(tts.ensure_audio_file, ["apple", " APPLE "]))
            self.assertEqual(paths[0], paths[1])
            self.assertEqual(paths[0].suffix, ".wav")
            self.assertEqual(tts.ensure_audio_file("apple"), paths[0])
            self.assertEqual(offline.call_count, 1)
            repaired = tts.ensure_audio_file("apple", rejected_path=paths[0])
            self.assertEqual(repaired, paths[0])
            self.assertEqual(offline.call_count, 2)
            self.assertEqual(len(list(tts.AUDIO_DIR.iterdir())), 2)

    def test_valid_legacy_cache_and_safe_names(self):
        tts.AUDIO_DIR.mkdir()
        legacy = tts.AUDIO_DIR / "make_up.wav"
        write_wav(legacy)
        self.assertEqual(tts.ensure_audio_file("make up"), legacy)
        with patch.object(tts, "_generate_with_edge_tts", side_effect=OSError), patch.object(
            tts, "_generate_with_windows_speech", side_effect=lambda word, path: write_wav(path)
        ):
            self.assertNotEqual(tts.ensure_audio_file("make_up"), legacy)
            self.assertEqual(tts.ensure_audio_file("../test").parent, tts.AUDIO_DIR)
            with self.assertRaises(ValueError):
                tts.ensure_audio_file("   ")


if __name__ == "__main__":
    unittest.main(verbosity=2)
