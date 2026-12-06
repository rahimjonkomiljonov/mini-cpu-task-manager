"""Race condition: two threads add 1 to a shared counter.

`counter += 1` is not one step. The CPU does three:

    LOAD   register <- counter
    ADD    register <- register + 1
    STORE  counter  <- register

If the threads are interleaved at the wrong moment, both load the same old value and one update is lost.
With a mutex, LOCK ... UNLOCK makes the three steps one indivisible unit: the other thread waits (BLOCKED).
"""

READY, BLOCKED, DONE = "ready", "blocked", "done"


class RaceThread:
    def __init__(self, name, ops):
        self.name = name
        self.ops = ops
        self.pc = 0
        self.reg = None                 # this thread's private register
        self.state = READY

    @property
    def next_op(self):
        return self.ops[self.pc] if self.pc < len(self.ops) else None


class RaceLab:
    def __init__(self, mutex=False, increments=2):
        self.mutex = bool(mutex)
        self.increments = increments
        body = ["LOAD", "ADD", "STORE"]
        ops = (["LOCK"] + body + ["UNLOCK"]) if self.mutex else body
        self.threads = [RaceThread(name, list(ops) * increments) for name in ("T1", "T2")]
        self.counter = 0                # the shared variable
        self.stores = 0                 # how many STOREs happened = how many updates the threads intended
        self.holder = None              # who holds the mutex
        self.waiters = []
        self.time = 0
        self.events = []
        self._last = None
        self._log("start", f"counter = 0. Each thread adds 1 to it {increments} times. "
                           f"Correct final value: {self.expected}. "
                           f"{'With a mutex.' if self.mutex else 'No mutex.'}")

    @property
    def expected(self):
        return len(self.threads) * self.increments

    @property
    def lost(self):
        """Updates that were stored by a thread but are not in the counter."""
        return self.stores - self.counter

    @property
    def finished(self):
        return all(th.state == DONE for th in self.threads)

    stalled = False

    def runnable(self, name):
        return self.thread(name).state == READY

    def thread(self, name):
        return next(th for th in self.threads if th.name == name)

    # ------------------------------------------------------------------ stepping

    def step(self):
        """Automatic mode: the threads take turns, one instruction each (the worst case without a mutex)."""
        names = [th.name for th in self.threads if th.state == READY]
        if not names:
            return []
        other = [n for n in names if n != self._last]
        return self.step_thread((other or names)[0])

    def step_thread(self, name):
        """Execute ONE instruction of the thread `name` (the user chooses the interleaving)."""
        first = len(self.events)
        th = self.thread(name)
        if th.state != READY:
            return []
        self._last = name
        op = th.next_op
        if op == "LOCK":
            if self.holder is None:
                self.holder = th
                self._log("dispatch", f"{name} LOCK: got the mutex")
            else:
                th.state = BLOCKED
                self.waiters.append(th)
                self._log("io", f"{name} LOCK: the mutex belongs to {self.holder.name}, so {name} is BLOCKED")
                self.time += 1
                return self.events[first:]
        elif op == "LOAD":
            th.reg = self.counter
            self._log("dispatch", f"{name} LOAD: register = {th.reg}")
        elif op == "ADD":
            th.reg += 1
            self._log("dispatch", f"{name} ADD: register = {th.reg}")
        elif op == "STORE":
            old = self.counter
            self.counter = th.reg
            self.stores += 1
            if self.counter <= old and self.stores > 1:
                self._log("fault", f"{name} STORE: counter = {self.counter}. "
                                   f"It overwrote {old}: an update is LOST")
            else:
                self._log("dispatch", f"{name} STORE: counter = {self.counter}")
        elif op == "UNLOCK":
            self.holder = None
            self._log("dispatch", f"{name} UNLOCK")
            if self.waiters:
                woken = self.waiters.pop(0)
                woken.state = READY
                self._log("io_done", f"{woken.name} wakes up: blocked -> ready")
        th.pc += 1
        self.time += 1
        if th.next_op is None:
            th.state = DONE
            self._log("finish", f"{name} finished")
        if self.finished:
            verdict = ("Correct." if self.counter == self.expected else
                       f"WRONG: {self.expected - self.counter} update(s) lost. That is a race condition.")
            self._log("finish", f"Final counter = {self.counter}, expected {self.expected}. {verdict}")
        return self.events[first:]

    def _log(self, kind, text):
        self.events.append((self.time, kind, text))
