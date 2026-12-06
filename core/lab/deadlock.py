"""Deadlock: two processes, two resources, taken in opposite order.

    P1:  request R1, request R2, work, release R2, release R1
    P2:  request R2, request R1, work, release R1, release R2

If P1 holds R1 and P2 holds R2, each waits for the other forever. A deadlock needs ALL FOUR conditions:

    1. mutual exclusion   a resource can be used by only one process at a time
    2. hold and wait      a process holds a resource while it waits for another
    3. no preemption      a resource cannot be taken away from its holder
    4. circular wait      P1 waits for P2, and P2 waits for P1 (a cycle)

Prevention means breaking one condition. `prevention` chooses which one:

    none               nothing is broken: the deadlock happens
    mutual_exclusion   the resources can be shared
    hold_and_wait      a process asks for all its resources at once, and holds nothing while it waits
    no_preemption      the OS takes a resource from a process that is itself blocked (it restarts later)
    circular_wait      every process asks in the same order: R1 before R2
"""

READY, BLOCKED, DONE, KILLED = "ready", "blocked", "done", "killed"

PREVENTIONS = ("none", "mutual_exclusion", "hold_and_wait", "no_preemption", "circular_wait")
CONDITIONS = ("mutual_exclusion", "hold_and_wait", "no_preemption", "circular_wait")


class Proc:
    def __init__(self, name, ops):
        self.name = name
        self.ops = ops
        self.pc = 0
        self.state = READY
        self.held = []                  # resources it holds, in the order it got them
        self.wants = []                 # resources it is waiting for

    @property
    def next_op(self):
        return self.ops[self.pc] if self.pc < len(self.ops) else None


class DeadlockLab:
    def __init__(self, prevention="none"):
        if prevention not in PREVENTIONS:
            raise ValueError(f"unknown prevention: {prevention}")
        self.prevention = prevention
        self.holders = {"R1": [], "R2": []}     # resource -> processes using it
        self.time = 0
        self.events = []
        self._last = None
        self._announced = False

        if prevention == "hold_and_wait":
            p1 = [("all", ("R1", "R2")), ("work",), ("release", "R1"), ("release", "R2")]
            p2 = [("all", ("R2", "R1")), ("work",), ("release", "R2"), ("release", "R1")]
        else:
            p1 = [("request", "R1"), ("request", "R2"), ("work",), ("release", "R2"), ("release", "R1")]
            first, second = ("R1", "R2") if prevention == "circular_wait" else ("R2", "R1")
            p2 = [("request", first), ("request", second), ("work",), ("release", second), ("release", first)]
        self.procs = [Proc("P1", p1), Proc("P2", p2)]
        self._log("start", f"Two processes, two resources. Prevention: {self.describe()}")

    def describe(self):
        return {
            "none": "none (all four conditions can hold)",
            "mutual_exclusion": "the resources can be shared (mutual exclusion broken)",
            "hold_and_wait": "ask for everything at once (hold and wait broken)",
            "no_preemption": "the OS may take a resource from a blocked process (no preemption broken)",
            "circular_wait": "same request order for everybody (circular wait broken)",
        }[self.prevention]

    def proc(self, name):
        return next(p for p in self.procs if p.name == name)

    # ------------------------------------------------------------------ the four conditions

    def wait_for(self):
        """The wait-for graph: {process: [processes it waits for]}."""
        graph = {p.name: [] for p in self.procs}
        for p in self.procs:
            if p.state == BLOCKED:
                for r in p.wants:
                    graph[p.name] += [q.name for q in self.holders[r] if q is not p]
        return graph

    def has_cycle(self):
        graph = self.wait_for()

        def reaches(start, node, seen):
            for nxt in graph[node]:
                if nxt == start or (nxt not in seen and reaches(start, nxt, seen | {nxt})):
                    return True
            return False
        return any(reaches(name, name, {name}) for name in graph)

    def conditions(self):
        """Which of the four deadlock conditions hold right now?"""
        anything_held = any(self.holders.values())
        return {
            "mutual_exclusion": self.prevention != "mutual_exclusion" and anything_held,
            "hold_and_wait": any(p.state == BLOCKED and p.held for p in self.procs),
            "no_preemption": self.prevention != "no_preemption" and anything_held,
            "circular_wait": self.has_cycle(),
        }

    @property
    def deadlocked(self):
        alive = [p for p in self.procs if p.state not in (DONE, KILLED)]
        return bool(alive) and all(p.state == BLOCKED for p in alive) and self.has_cycle()

    @property
    def finished(self):
        return all(p.state in (DONE, KILLED) for p in self.procs)

    @property
    def stalled(self):
        return self.deadlocked

    # ------------------------------------------------------------------ stepping

    def step(self):
        """One instruction of the next process that can run (the processes take turns)."""
        first = len(self.events)
        ready = [p for p in self.procs if p.state == READY]
        if ready:
            other = [p for p in ready if p.name != self._last]
            self._execute((other or ready)[0])
            self.time += 1
        if self.deadlocked and not self._announced:
            self._announced = True
            holds = [f"{p.name} holds {','.join(p.held)} and waits for {','.join(p.wants)}" for p in self.procs]
            self._log("fault", "DEADLOCK: " + "; ".join(holds) + ". Nobody can ever continue.")
        return self.events[first:]

    def _execute(self, p):
        self._last = p.name
        op = p.next_op
        if op[0] == "request":
            if not self._request(p, op[1]):
                return
        elif op[0] == "all":
            wanted = [r for r in op[1] if self.holders[r] and p not in self.holders[r]]
            if wanted:
                p.state, p.wants = BLOCKED, wanted
                self._log("io", f"{p.name} needs {' and '.join(op[1])} together; {', '.join(wanted)} is busy, "
                                f"so {p.name} waits and holds NOTHING")
                return
            for r in op[1]:
                self._grant(p, r)
            self._log("dispatch", f"{p.name} got {' and '.join(op[1])} at the same moment")
        elif op[0] == "work":
            self._log("dispatch", f"{p.name} works with {' and '.join(p.held)}")
        elif op[0] == "release":
            self._release(p, op[1])
            self._log("dispatch", f"{p.name} released {op[1]}")
        p.pc += 1
        if p.next_op is None:
            p.state = DONE
            self._log("finish", f"{p.name} finished")

    def _request(self, p, r):
        """Try to give resource r to p. Returns True when p got it (and may go on)."""
        others = [q for q in self.holders[r] if q is not p]
        if not others or self.prevention == "mutual_exclusion":
            self._grant(p, r)
            shared = " (shared: both may use it)" if others else ""
            self._log("dispatch", f"{p.name} requested {r}: granted{shared}")
            return True
        holder = others[0]
        if self.prevention == "no_preemption" and holder.state == BLOCKED:
            self._log("manage", f"{p.name} requested {r}, but {holder.name} holds it while it is blocked: "
                                f"the OS PREEMPTS {r} and restarts {holder.name} later")
            for held in list(holder.held):
                self._release(holder, held)
            holder.pc, holder.state, holder.wants = 0, READY, []
            self._grant(p, r)
            return True
        p.state, p.wants = BLOCKED, [r]
        self._log("io", f"{p.name} requested {r}: held by {holder.name}, so {p.name} WAITS "
                        f"(it holds {', '.join(p.held) or 'nothing'})")
        return False

    def _grant(self, p, r):
        self.holders[r].append(p)
        p.held.append(r)

    def _release(self, p, r):
        self.holders[r].remove(p)
        p.held.remove(r)
        for q in self.procs:            # whoever waited for r tries again
            if q.state == BLOCKED and r in q.wants:
                q.state, q.wants = READY, []
                self._log("io_done", f"{q.name} wakes up: {r} is free")

    # ------------------------------------------------------------------ recovery

    def victim(self):
        """The process to kill to break a deadlock: the one that has done the least work."""
        alive = [p for p in self.procs if p.state not in (DONE, KILLED)]
        return min(alive, key=lambda p: (p.pc, -self.procs.index(p))) if alive else None

    def recover(self):
        """Break the deadlock by terminating a victim: its resources go back to the system."""
        first = len(self.events)
        victim = self.victim()
        if not self.deadlocked or victim is None:
            return []
        for r in list(victim.held):
            self._release(victim, r)
        victim.state, victim.wants = KILLED, []
        self._announced = False
        self._log("manage", f"Recovery: the OS terminates {victim.name} (it has done the least work). "
                            f"Its resources are free again")
        return self.events[first:]

    def _log(self, kind, text):
        self.events.append((self.time, kind, text))
