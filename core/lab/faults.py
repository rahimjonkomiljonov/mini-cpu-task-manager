"""Fault containment: a fault should damage only the unit that caused it.

    process A   three threads A1, A2, A3. Threads share ONE address space (the memory of A).
    process B   one thread B1, with its own private memory
    process C   one thread C1, with its own private memory

    - A fault in a THREAD crashes its whole process (the siblings share the damaged memory),
      but the other processes are not affected: the process is the unit of containment.
    - An illegal write into another process's memory is stopped by memory protection (the MMU):
      only the offender is terminated. Without protection the write succeeds and corrupts the victim.
"""

ALIVE, CRASHED = "running", "crashed"
GOOD = {"A": 100, "B": 200, "C": 300}       # the correct content of every process's memory
LIMIT = 16                                  # the demo ends after this many ticks


class FaultThread:
    def __init__(self, name, process):
        self.name, self.process = name, process
        self.work = 0                       # units of work done


class FaultProcess:
    def __init__(self, name, thread_names):
        self.name = name
        self.threads = [FaultThread(n, self) for n in thread_names]
        self.memory = GOOD[name]
        self.state = ALIVE
        self.reason = ""

    @property
    def work(self):
        return sum(th.work for th in self.threads)


class FaultLab:
    def __init__(self, protection=True):
        self.protection = bool(protection)
        self.processes = [FaultProcess("A", ["A1", "A2", "A3"]), FaultProcess("B", ["B1"]),
                          FaultProcess("C", ["C1"])]
        self.time = 0
        self.events = []
        self.plan = None
        self._log("start", f"Processes A (3 threads), B and C. Memory protection: "
                           f"{'ON' if self.protection else 'OFF'}")

    def process(self, name):
        return next(p for p in self.processes if p.name == name)

    def schedule(self, action, at=3):
        """Do `action` ("thread", "process" or "write") automatically at tick `at`."""
        self.plan = (action, at)

    @property
    def alive(self):
        return [p for p in self.processes if p.state == ALIVE]

    @property
    def finished(self):
        return self.time >= LIMIT or not self.alive

    stalled = False

    # ------------------------------------------------------------------ ticks

    def step(self):
        first = len(self.events)
        if self.finished:
            return []
        if self.plan and self.time == self.plan[1]:
            action, _at = self.plan
            self.plan = None
            {"thread": self.crash_thread, "process": self.crash_process, "write": self.illegal_write}[action]()
        for p in self.alive:
            if p.memory != GOOD[p.name]:        # the process uses its memory and finds garbage
                self._crash(p, f"its memory holds {p.memory} instead of {GOOD[p.name]}")
                continue
            for th in p.threads:
                th.work += 1
        self.time += 1
        if self.finished:
            names = ", ".join(p.name for p in self.alive) or "nobody"
            self._log("finish", f"End of the demo. Still running: {names}")
        return self.events[first:]

    # ------------------------------------------------------------------ faults

    def crash_thread(self, name="A2"):
        """A thread does something illegal. The whole process dies, the other processes do not notice."""
        th = next(t for p in self.processes for t in p.threads if t.name == name)
        p = th.process
        if p.state == ALIVE:
            siblings = [t.name for t in p.threads if t is not th]
            extra = f"; its threads {', '.join(siblings)} share the same memory, so they die with it" if siblings else ""
            self._log("fault", f"FAULT in thread {th.name}{extra}")
            self._crash(p, f"thread {th.name} faulted")

    def crash_process(self, name="B"):
        p = self.process(name)
        if p.state == ALIVE:
            self._log("fault", f"FAULT in process {p.name}")
            self._crash(p, "faulted")

    def illegal_write(self, offender="C", victim="B"):
        """`offender` writes into the memory of `victim`."""
        c, b = self.process(offender), self.process(victim)
        if c.state != ALIVE:
            return
        if self.protection:
            self._log("fault", f"{c.name} writes into the memory of {b.name}: the memory protection stops it "
                               f"(segmentation fault). Only {c.name} is terminated; {b.name}'s memory is unchanged")
            self._crash(c, "illegal memory access")
        else:
            b.memory = 666
            self._log("fault", f"{c.name} writes into the memory of {b.name}: nothing stops it. "
                               f"The memory of {b.name} now holds garbage")

    def _crash(self, p, reason):
        p.state, p.reason = CRASHED, reason
        survivors = ", ".join(q.name for q in self.alive if q is not p) or "nobody"
        self._log("fault", f"Process {p.name} terminated ({reason}). Still running: {survivors}")

    def _log(self, kind, text):
        self.events.append((self.time, kind, text))
