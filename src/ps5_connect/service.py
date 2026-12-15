"""Serialized, bounded command worker for a single PSN session."""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from uuid import uuid4

from .cloud import title_id


class BusyError(RuntimeError):
    pass


class Service:
    def __init__(self, client, max_pending=4, max_history=128):
        self.client = client
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.lock = Lock()
        self.jobs = {}
        self.max_pending = max_pending
        self.max_history = max_history
        self.pending = 0

    def read(self, fn, *args):
        # Reads share the same serialized transport and bounded queue.
        with self.lock:
            if self.pending >= self.max_pending:
                raise BusyError("Queue full")
            self.pending += 1
            try:
                future = self.executor.submit(fn, *args)
            except Exception:
                self.pending -= 1
                raise
        try:
            return future.result()
        finally:
            with self.lock:
                self.pending -= 1

    def launch(self, duid, game):
        game = title_id(game)
        with self.lock:
            if self.pending >= self.max_pending:
                raise BusyError("Queue full")
            for key, row in list(self.jobs.items()):
                if len(self.jobs) < self.max_history:
                    break
                if row["status"] in {"completed", "unknown"}:
                    del self.jobs[key]
            if len(self.jobs) >= self.max_history:
                raise BusyError("History full")
            key = uuid4().hex
            self.jobs[key] = {"operation_id": key, "status": "queued"}
            self.pending += 1
            try:
                self.executor.submit(self._run, key, duid, game)
            except Exception:
                self.pending -= 1
                del self.jobs[key]
                raise
            return dict(self.jobs[key])

    def _update(self, key, **fields):
        with self.lock:
            self.jobs[key].update(fields)

    def _run(self, key, duid, game):
        try:
            self._update(key, status="submitting")
            result = self.client.launch(
                duid, game, timeout=60,
                on_submitted=lambda command: self._update(
                    key, status="submitted", command_id=command))
            self._update(key, **result)
        except Exception as exc:
            # A network error may occur after Sony accepted a command.
            # Never auto-retry or expose raw transport errors.
            self._update(key, status="unknown", error=type(exc).__name__)
        finally:
            with self.lock:
                self.pending -= 1

    def status(self, key):
        with self.lock:
            return dict(self.jobs[key]) if key in self.jobs else None

    def close(self):
        self.executor.shutdown(wait=True)
