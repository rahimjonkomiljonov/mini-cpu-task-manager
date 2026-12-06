"""Concurrency and multithreading: one program, several threads, one or two CPU cores.

The program is a small photo application with three tasks:

    Download  1 unit of CPU, waits 4 ticks for the network (I/O), 1 unit of CPU
    UI        4 units of CPU (the window must stay responsive)
    Resize    4 units of CPU

Multithreaded: every task is a thread. The threads SHARE the memory of the process (the counters below),
but each has its OWN program counter (PC). While one thread waits for I/O, the others use the CPU.
Single-threaded: one thread does the three tasks one after the other, so the whole program stops
while the download waits.

One core: the threads take turns (concurrency). Two cores: two threads run at the same instant (parallelism).
"""

READY, RUNNING, BLOCKED, DONE = "ready", "running", "blocked", "done"

TASKS = {                       # task -> list of instructions ("cpu" or "io")
    "Download": ["cpu", "io", "io", "io", "io", "cpu"],
    "UI": ["cpu"] * 4,
    "Resize": ["cpu"] * 4,
}
MEMORY_NAMES = {"Download": "downloaded", "UI": "drawn", "Resize": "resized"}


class Thread:
    def __init__(self, name, program):
        self.name = name
        self.program = program          # [(kind, task), ...]
        self.pc = 0                     # this thread's own program counter
        self.state = READY
        self.lane = []                  # one symbol per tick: "1" / "2" (on that core), "io", "ready", "done"

    @property
    def next_kind(self):
        return self.program[self.pc][0] if self.pc < len(self.program) else None


class ThreadsLab:
    def __init__(self, cores=1, multithreaded=True):
        self.cores = 2 if cores == 2 else 1
        self.multithreaded = bool(multithreaded)
        self.time = 0
        self.events = []
        self.memory = {name: 0 for name in MEMORY_NAMES.values()}   # shared by all threads of the process
        self.first_run = {}             # task -> first tick in which it used the CPU (how soon it reacted)
        self.finish = {}                # task -> tick at which its last instruction was done
        self.idle_core_ticks = 0        # core-ticks in which a core had nothing to do

        order = ["UI", "Download", "Resize"]
        if self.multithreaded:
            self.threads = [Thread(task, [(kind, task) for kind in TASKS[task]]) for task in order]
        else:                           # one thread, all the work one after the other
            program = [(kind, task) for task in ("Download", "UI", "Resize") for kind in TASKS[task]]
            self.threads = [Thread("main", program)]
        self.queue = list(self.threads)             # the ready queue, in order
        kind = "multithreaded" if self.multithreaded else "single-threaded"
        self._log("start", f"{kind} program on {self.cores} core(s): "
                           f"{len(self.threads)} thread(s) in ONE process, sharing its memory")

    # ------------------------------------------------------------------ one tick

    @property
    def finished(self):
        return all(th.state == DONE for th in self.threads)

    stalled = False

    def step(self):
        first = len(self.events)
        if self.finished:
            return []
        t = self.time
        chosen = [self.queue.pop(0) for _ in range(min(self.cores, len(self.queue)))]
        blocked = [th for th in self.threads if th.state == BLOCKED]

        for th in self.threads:         # what every thread does during this tick (for the timeline)
            if th in chosen:
                th.lane.append(str(chosen.index(th) + 1))
            elif th in blocked:
                th.lane.append("io")
            else:
                th.lane.append("done" if th.state == DONE else "ready")
        self.idle_core_ticks += self.cores - len(chosen)

        for number, th in enumerate(chosen, start=1):
            _kind, task = th.program[th.pc]
            th.state = RUNNING
            th.pc += 1
            self.memory[MEMORY_NAMES[task]] += 1
            self.first_run.setdefault(task, t)
            self._log("dispatch", f"core {number} runs {th.name} ({task}, PC={th.pc}/{len(th.program)})")
        for th in blocked:              # I/O devices work without a CPU core
            th.pc += 1
        self.time = t + 1

        for th in blocked:              # the I/O of a blocked thread may be complete now
            if th.pc >= len(th.program):
                self._done(th)
            elif th.next_kind == "cpu":
                th.state = READY
                self.queue.append(th)
                self._log("io_done", f"{th.name} completed I/O: blocked -> ready")
        for th in chosen:
            if th.pc >= len(th.program):
                self._done(th)
            elif th.next_kind == "io":
                th.state = BLOCKED
                self._log("io", f"{th.name} waits for I/O. The other threads keep the CPU busy"
                          if self.multithreaded else
                          f"{th.name} waits for I/O. It is the ONLY thread, so the whole program stops")
            else:
                th.state = READY
                self.queue.append(th)
        if self.finished:
            self._log("finish", f"All threads finished at t={self.time}. "
                                f"Idle core time: {self.idle_core_ticks} tick(s)")
        return self.events[first:]

    def _done(self, th):
        th.state = DONE
        if th.program:
            self.finish[th.program[-1][1]] = self.time
        self._log("finish", f"{th.name} finished")

    def _log(self, kind, text):
        self.events.append((self.time, kind, text))
