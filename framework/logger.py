import threading
import queue
import time
import sys
import json
from typing import Optional, Callable, Dict, Any

class LogLevel:
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50

    names = {
        DEBUG: "DEBUG",
        INFO: "INFO",
        WARNING: "WARNING",
        ERROR: "ERROR",
        CRITICAL: "CRITICAL"
    }

    @classmethod
    def name(cls, level):
        return cls.names.get(level, "INFO")

class LoggerThread(threading.Thread):
    def __init__(self, log_queue: queue.Queue, filename: Optional[str] = None, flush_interval: float = 1.0):
        super().__init__(daemon=True)
        self.log_queue = log_queue
        self.filename = filename
        self.flush_interval = flush_interval
        self._stopped = threading.Event()

    def run(self):
        file = open(self.filename, 'a') if self.filename else None
        try:
            while not self._stopped.is_set():
                try:
                    item = self.log_queue.get(timeout=self.flush_interval)
                    self._write_line(item, file)
                except queue.Empty:
                    if file:
                        file.flush()
                while True:
                    try:
                        item = self.log_queue.get_nowait()
                        self._write_line(item, file)
                    except queue.Empty:
                        break
        finally:
            if file:
                file.flush()
                file.close()

    def _write_line(self, line, file):
        if file:
            file.write(line + "\n")
        else:
            sys.stdout.write(line + "\n")

    def stop(self):
        self._stopped.set()

class Logger:
    def __init__(self, filename: Optional[str] = None, level: int = LogLevel.INFO):
        self.log_queue = queue.Queue()
        self.level = level
        self.filename = filename
        self.thread = LoggerThread(self.log_queue, filename)
        self.thread.start()
        self.external_handler: Optional[Callable[[Dict[str, Any]], None]] = None

    def set_level(self, level: int):
        self.level = level

    def set_external_handler(self, handler: Callable[[Dict[str, Any]], None]):
        """Set a function to handle log entries externally (e.g., ELK, Sentry)."""
        self.external_handler = handler

    def _log(self, level: int, msg: str, context: Optional[Dict[str, Any]] = None):
        if level >= self.level:
            entry = {
                "timestamp": time.strftime('%Y-%m-%dT%H:%M:%S'),
                "level": LogLevel.name(level),
                "message": msg
            }
            if context:
                entry.update(context)
            line = json.dumps(entry, default=str)
            self.log_queue.put_nowait(line)
            if self.external_handler:
                try:
                    self.external_handler(entry)
                except Exception as e:
                    # Fallback: log the failure to send externally
                    fallback = {
                        "timestamp": time.strftime('%Y-%m-%dT%H:%M:%S'),
                        "level": "ERROR",
                        "message": f"External log handler failed: {e}",
                        "original_log": entry
                    }
                    self.log_queue.put_nowait(json.dumps(fallback, default=str))

    def debug(self, msg: str, context: Optional[Dict[str, Any]] = None):
        self._log(LogLevel.DEBUG, msg, context)

    def info(self, msg: str, context: Optional[Dict[str, Any]] = None):
        self._log(LogLevel.INFO, msg, context)

    def warning(self, msg: str, context: Optional[Dict[str, Any]] = None):
        self._log(LogLevel.WARNING, msg, context)

    def error(self, msg: str, context: Optional[Dict[str, Any]] = None):
        self._log(LogLevel.ERROR, msg, context)

    def critical(self, msg: str, context: Optional[Dict[str, Any]] = None):
        self._log(LogLevel.CRITICAL, msg, context)

    def stop(self):
        self.thread.stop()

# Singleton logger instance for framework-wide use
logger = Logger()

