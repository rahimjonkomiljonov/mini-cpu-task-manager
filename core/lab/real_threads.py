"""Real threads: the race condition with Python's own threading module.

This is the only part of the lab that is NOT deterministic: the operating system decides when the threads run.
`time.sleep(0)` between the read and the write gives the other threads a chance to run, exactly in the place
where a race condition hurts, so the unlocked version loses updates almost every time. The number of lost
updates differs from run to run. With a lock the result is always exact.
"""

import threading
import time


def run_counter(use_lock, threads=2, increments=500):
    """Start `threads` threads that each add 1 to a shared counter `increments` times.

    Returns (final value, expected value).
    """
    counter = [0]
    lock = threading.Lock()

    def add_one():
        value = counter[0]              # LOAD
        time.sleep(0)                   # the OS may switch to another thread right here
        counter[0] = value + 1          # ADD + STORE

    def work():
        for _ in range(increments):
            if use_lock:
                with lock:
                    add_one()
            else:
                add_one()

    workers = [threading.Thread(target=work) for _ in range(threads)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    return counter[0], threads * increments


class BackgroundRun:
    """Runs run_counter() in a worker thread so that a window stays responsive.

    The window must never be touched from the worker thread (tkinter is not thread-safe):
    the window asks `done` with after(), and reads `result` when it is True.
    """

    def __init__(self, use_lock, **options):
        self.result = None
        self._thread = threading.Thread(target=self._work, args=(use_lock,), kwargs=options, daemon=True)
        self._thread.start()

    def _work(self, use_lock, **options):
        self.result = run_counter(use_lock, **options)

    @property
    def done(self):
        return self.result is not None
