import json
import queue
import tempfile
import threading
import time
from unittest.mock import MagicMock, patch

import pytest

from framework.logger import Logger, LoggerThread, LogLevel


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def log():
    instance = Logger(level=LogLevel.DEBUG)
    yield instance
    instance.stop()
    instance.thread.join(timeout=2)


# ---------------------------------------------------------------------------
# Level filtering
# ---------------------------------------------------------------------------

class TestLevelFiltering:
    def test_info_level_suppresses_debug(self):
        """Logger at INFO level: debug() call must not enqueue anything."""
        instance = Logger(level=LogLevel.INFO)
        try:
            instance.debug("should be filtered")
            assert instance.log_queue.empty()
        finally:
            instance.stop()
            instance.thread.join(timeout=2)

    def test_debug_level_passes_debug(self):
        """Logger at DEBUG level: debug() call enqueues an item."""
        instance = Logger(level=LogLevel.DEBUG)
        try:
            instance.debug("should appear")
            assert not instance.log_queue.empty()
        finally:
            instance.stop()
            instance.thread.join(timeout=2)

    def test_set_level_warning_suppresses_info(self, log):
        """After set_level(WARNING), info() must not enqueue anything."""
        log.set_level(LogLevel.WARNING)
        log.info("should be filtered")
        assert log.log_queue.empty()

    def test_set_level_warning_passes_warning(self, log):
        """After set_level(WARNING), warning() must enqueue an item."""
        log.set_level(LogLevel.WARNING)
        log.warning("should appear")
        assert not log.log_queue.empty()


# ---------------------------------------------------------------------------
# Queue populated synchronously
# ---------------------------------------------------------------------------

class TestQueueSynchronous:
    def test_info_enqueues_immediately(self, log):
        """Queue is non-empty immediately after info() — before thread drains it."""
        log.set_level(LogLevel.INFO)
        log.info("hello")
        assert not log.log_queue.empty()

    def test_enqueued_item_is_valid_json(self, log):
        """Item placed on queue is a valid JSON string."""
        log.info("test message")
        raw = log.log_queue.get_nowait()
        # Must not raise
        parsed = json.loads(raw)
        assert isinstance(parsed, dict)


# ---------------------------------------------------------------------------
# JSON structure
# ---------------------------------------------------------------------------

class TestJsonStructure:
    def _drain_one(self, log) -> dict:
        raw = log.log_queue.get_nowait()
        return json.loads(raw)

    def test_entry_has_required_keys(self, log):
        log.info("structure test")
        entry = self._drain_one(log)
        assert "timestamp" in entry
        assert "level" in entry
        assert "message" in entry

    def test_level_is_string_name_not_integer(self, log):
        log.info("level name test")
        entry = self._drain_one(log)
        assert entry["level"] == "INFO"
        assert not isinstance(entry["level"], int)

    def test_message_matches_input(self, log):
        log.info("exact message text")
        entry = self._drain_one(log)
        assert entry["message"] == "exact message text"

    def test_context_merged_at_top_level(self, log):
        log.info("with context", {"request_id": "abc", "user": "x"})
        entry = self._drain_one(log)
        assert entry["request_id"] == "abc"
        assert entry["user"] == "x"

    def test_context_does_not_override_core_keys(self, log):
        """Ensure message and level remain correct even when context is present."""
        log.info("ctx msg", {"request_id": "xyz"})
        entry = self._drain_one(log)
        assert entry["message"] == "ctx msg"
        assert entry["level"] == "INFO"


# ---------------------------------------------------------------------------
# All log-level methods
# ---------------------------------------------------------------------------

class TestAllLogMethods:
    CASES = [
        ("debug",    LogLevel.DEBUG,    "DEBUG"),
        ("info",     LogLevel.INFO,     "INFO"),
        ("warning",  LogLevel.WARNING,  "WARNING"),
        ("error",    LogLevel.ERROR,    "ERROR"),
        ("critical", LogLevel.CRITICAL, "CRITICAL"),
    ]

    @pytest.mark.parametrize("method,_level,expected_name", CASES)
    def test_method_enqueues_correct_level_name(self, method, _level, expected_name):
        """Each log method produces an entry whose 'level' is the correct string."""
        instance = Logger(level=LogLevel.DEBUG)
        try:
            getattr(instance, method)("test")
            raw = instance.log_queue.get_nowait()
            entry = json.loads(raw)
            assert entry["level"] == expected_name
        finally:
            instance.stop()
            instance.thread.join(timeout=2)


# ---------------------------------------------------------------------------
# External handler
# ---------------------------------------------------------------------------

class TestExternalHandler:
    def test_external_handler_called(self, log):
        """set_external_handler: handler is invoked when a log is emitted."""
        handler = MagicMock()
        log.set_external_handler(handler)
        log.info("trigger handler")
        handler.assert_called_once()

    def test_external_handler_receives_dict(self, log):
        """Entry passed to external handler is a dict, not a string."""
        received = []
        log.set_external_handler(lambda entry: received.append(entry))
        log.info("dict check")
        assert len(received) == 1
        assert isinstance(received[0], dict)

    def test_external_handler_receives_correct_entry(self, log):
        """Entry dict contains the expected keys and values."""
        received = []
        log.set_external_handler(lambda entry: received.append(entry))
        log.info("payload", {"trace_id": "t1"})
        entry = received[0]
        assert entry["message"] == "payload"
        assert entry["level"] == "INFO"
        assert entry["trace_id"] == "t1"

    def test_failing_external_handler_enqueues_fallback(self, log):
        """External handler raising exception → original + fallback both enqueued."""
        def bad_handler(entry):
            raise RuntimeError("boom")

        log.set_external_handler(bad_handler)
        log.info("will fail handler")

        # Two items: original log + fallback error entry
        assert log.log_queue.qsize() == 2

    def test_fallback_entry_is_error_with_expected_message(self, log):
        """Fallback entry has level ERROR and message mentioning the failure."""
        def bad_handler(entry):
            raise ValueError("handler crash")

        log.set_external_handler(bad_handler)
        log.info("trigger")

        # Drain both items
        first = json.loads(log.log_queue.get_nowait())
        second = json.loads(log.log_queue.get_nowait())

        # First item is the original log
        assert first["message"] == "trigger"

        # Second item is the fallback
        assert second["level"] == "ERROR"
        assert "External log handler failed" in second["message"]


# ---------------------------------------------------------------------------
# LoggerThread — stdout output
# ---------------------------------------------------------------------------

class TestLoggerThreadStdout:
    def test_writes_to_stdout_when_no_filename(self):
        """LoggerThread with filename=None writes lines to sys.stdout."""
        q = queue.Queue()
        t = LoggerThread(q, filename=None, flush_interval=0.01)

        with patch("sys.stdout") as mock_stdout:
            t.start()
            q.put_nowait('{"level":"INFO","message":"stdout test"}')
            # Give the thread time to drain the queue
            time.sleep(0.05)
            t.stop()
            t.join(timeout=2)

        calls = [str(c) for c in mock_stdout.write.call_args_list]
        assert any("stdout test" in c for c in calls)


# ---------------------------------------------------------------------------
# LoggerThread — file output
# ---------------------------------------------------------------------------

class TestLoggerThreadFile:
    """Test LoggerThread file-output path directly, bypassing Logger's default thread."""

    def _make_file_thread(self, tmpfile):
        """Return a started LoggerThread writing to tmpfile with a fast flush interval."""
        q = queue.Queue()
        t = LoggerThread(q, filename=tmpfile, flush_interval=0.01)
        t.start()
        return q, t

    def test_writes_to_file_when_filename_given(self):
        """LoggerThread with filename writes a JSON line to that file."""
        import os
        tmpfile = tempfile.mktemp(suffix=".log")
        try:
            q, t = self._make_file_thread(tmpfile)
            entry = json.dumps({"timestamp": "2026-01-01T00:00:00", "level": "INFO", "message": "hello"})
            q.put_nowait(entry)
            # Wait long enough for the thread to drain the item before we stop it.
            # The thread blocks on queue.get(timeout=flush_interval); a sleep longer
            # than that guarantees the item is consumed before _stopped is checked.
            time.sleep(0.05)
            t.stop()
            t.join(timeout=2)

            with open(tmpfile) as f:
                lines = [l.strip() for l in f if l.strip()]

            assert len(lines) >= 1
            parsed = json.loads(lines[0])
            assert parsed["message"] == "hello"
        finally:
            try:
                os.unlink(tmpfile)
            except FileNotFoundError:
                pass

    def test_file_contains_valid_json_lines(self):
        """Every line written to the log file by LoggerThread is valid JSON."""
        import os
        tmpfile = tempfile.mktemp(suffix=".log")
        try:
            q, t = self._make_file_thread(tmpfile)
            messages = [
                {"timestamp": "2026-01-01T00:00:00", "level": "INFO",    "message": "line one"},
                {"timestamp": "2026-01-01T00:00:01", "level": "WARNING", "message": "line two"},
                {"timestamp": "2026-01-01T00:00:02", "level": "ERROR",   "message": "line three"},
            ]
            for m in messages:
                q.put_nowait(json.dumps(m))
            # Wait for the thread to drain all items before stopping.
            time.sleep(0.05)
            t.stop()
            t.join(timeout=2)

            with open(tmpfile) as f:
                lines = [l.strip() for l in f if l.strip()]

            assert len(lines) == 3
            for line in lines:
                json.loads(line)  # Must not raise
        finally:
            try:
                os.unlink(tmpfile)
            except FileNotFoundError:
                pass


# ---------------------------------------------------------------------------
# stop() semantics
# ---------------------------------------------------------------------------

class TestStopSemantics:
    def test_stop_sets_stopped_event(self, log):
        """After logger.stop(), the thread's _stopped event is set."""
        log.stop()
        assert log.thread._stopped.is_set()

    def test_thread_exits_after_stop(self, log):
        """Thread terminates within a reasonable time after stop()."""
        log.stop()
        log.thread.join(timeout=2)
        assert not log.thread.is_alive()
