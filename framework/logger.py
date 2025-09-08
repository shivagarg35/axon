import threading
import queue
import time
import sys
from typing import Optional

log_queue: queue.Queue = queue.Queue()

class LoggerThread(threading.Thread):
    def __init__(self, filename: Optional[str] = None, flush_interval: float = 1.0):
        super().__init__(daemon=True)
        self.filename = filename
        self.flush_interval = flush_interval
        self._stopped = threading.Event()
        self._buffer = []

    def run(self):
        file = open(self.filename, 'a') if self.filename else None
        try:
            while not self._stopped.is_set():
                try:
                    item = log_queue.get(timeout=self.flush_interval)
                    self._write_line(item, file)
                except queue.Empty:
                    # flush
                    if file:
                        file.flush()
                # drain quickly
                while True:
                    try:
                        item = log_queue.get_nowait()
                        self._write_line(item, file)
                    except queue.Empty:
                        break
        finally:
            if file:
                file.flush(); file.close()

    def _write_line(self, line, file):
        ts = time.strftime('%Y-%m-%d %H:%M:%S')
        formatted = f"[{ts}] {line}\n"
        if file:
            file.write(formatted)
        else:
            sys.stdout.write(formatted)

    def stop(self):
        self._stopped.set()