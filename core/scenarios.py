"""The demo buttons: every button of the Demos tab is one entry of this file.

A SCHEDULING demo is a workload together with the policy and the settings that make one
behaviour visible. A LAB demo opens a page of the Concurrency lab with prepared options.

The numbers quoted in the "watch" texts are checked by tests/test_scenarios.py.
"""

from core import samples
from core.pcb import PCB


class Scenario:
    """One scheduling demo."""

    def __init__(self, key, button, policy, processes, watch, quantum=2, cs_cost=0, aging=False):
        self.key = key                  # a short unique name, used by the tests
        self.button = button            # the text on the button
        self.policy = policy            # a policy name from the `policies` package
        self.processes = processes      # [(pid, arrival, burst, priority, io_at, io_time), ...]
        self.watch = watch              # what the viewer should look at
        self.quantum = quantum
        self.cs_cost = cs_cost
        self.aging = aging

    def build(self):
        """The workload as a list of fresh PCBs."""
        return [PCB(*spec) for spec in self.processes]


class LabDemo:
    """One demo of the Concurrency lab."""

    def __init__(self, key, button, page, watch, **options):
        self.key = key
        self.button = button
        self.page = page                # "threads", "race", "deadlock" or "faults"
        self.watch = watch
        self.options = options          # handed to the page


# ---- the workloads that are not already in core/samples.py ----
EQUAL_IN_ORDER = [("P1", 0, 4), ("P2", 1, 4), ("P3", 2, 4), ("P4", 3, 4)]
SIMILAR_JOBS = [("P1", 0, 3), ("P2", 1, 3), ("P3", 2, 4), ("P4", 3, 3)]
SHORT_STREAM = [("S1", 0, 2), ("L", 0, 8), ("S2", 1, 2), ("S3", 3, 2), ("S4", 5, 2),
                ("S5", 7, 2), ("S6", 9, 2), ("S7", 11, 2)]
LONG_FIRST = [("L", 0, 8), ("S1", 1, 2), ("S2", 2, 1), ("S3", 3, 2)]
INTERRUPTED = [("L", 0, 6), ("S1", 1, 2), ("S2", 3, 2), ("S3", 5, 2), ("S4", 7, 2), ("S5", 9, 2)]
FOUR_EQUAL = [("P1", 0, 6), ("P2", 0, 6), ("P3", 0, 6), ("P4", 0, 6)]

CONVOY = samples.SAMPLES["Convoy effect"]
STARVATION = samples.SAMPLES["Starvation and aging"]
CLASSIC = samples.SAMPLES["Classic mix"]


# The Demos tab shows these groups: (title, explanation, [demos]).
GROUPS = [
    ("Preemptive or non-preemptive",
     "Non-preemptive: the running process keeps the CPU. Preemptive: the scheduler may take it away.",
     [
         Scenario("sjf_np", "SJF (non-preemptive)", "SJF", LONG_FIRST,
                  "L starts first and keeps the CPU for all 8 ticks, although shorter jobs arrive."),
         Scenario("srtf_p", "SRTF (preemptive)", "SRTF", LONG_FIRST,
                  "Same processes: at t=1 the shorter S1 takes the CPU away from L."),
         Scenario("prio_np", "Priority", "Priority", CLASSIC,
                  "P2 is the most important, but waits until P1 has finished. Average response 5.50."),
         Scenario("prio_p", "Priority (preemptive)", "Priority (preemptive)", CLASSIC,
                  "Same processes: P2 takes the CPU as soon as it arrives. Average response 3.00."),
     ]),
    ("FCFS: First-Come, First-Served",
     "Fair in order of arrival. Unfair to short jobs that arrive behind a long one (convoy effect).",
     [
         Scenario("fcfs_fair", "Fair outcome", "FCFS", EQUAL_IN_ORDER,
                  "Equal jobs run in the order they arrived. Average waiting 4.50, longest 9."),
         Scenario("fcfs_unfair", "Unfair outcome (convoy)", "FCFS", CONVOY,
                  "Three tiny jobs wait behind the long P1. Average waiting 10.50, longest 16."),
     ]),
    ("SJF: Shortest Job First",
     "Low average waiting time, but a long job can be passed again and again by shorter ones.",
     [
         Scenario("sjf_fair", "Fair outcome", "SJF", SIMILAR_JOBS,
                  "The jobs are similar, so nobody is pushed far back. Average waiting 3.00, longest 7."),
         Scenario("sjf_unfair", "Unfair outcome", "SJF", SHORT_STREAM,
                  "L is ready from t=0, but every new short job passes it. L waits 14, the others at most 1."),
     ]),
    ("SRTF: Shortest Remaining Time First",
     "Preemptive SJF: a shorter newcomer takes the CPU at once.",
     [
         Scenario("srtf_fair", "Good outcome", "SRTF", LONG_FIRST,
                  "The short jobs get through quickly. Average waiting 1.75 (SJF on the same jobs: 5.50)."),
         Scenario("srtf_unfair", "Unfair outcome", "SRTF", INTERRUPTED,
                  "L starts, is interrupted at t=1 and comes back only at t=11. L waits 10, the others 0."),
     ]),
    ("Priority scheduling and starvation",
     "The best priority (lowest number) wins. A low-priority process may wait very long; aging helps.",
     [
         Scenario("starvation", "Starvation", "Priority", STARVATION,
                  "P1 (priority 5) is ready from t=0 but runs last. It waits 17 ticks."),
         Scenario("aging", "Fix it with aging", "Priority", STARVATION,
                  "P1's priority improves while it waits. It waits 12 ticks instead of 17; "
                  "the average rises from 3.14 to 3.86.", aging=True),
     ]),
    ("Round Robin",
     "Everybody gets one time quantum in turn. The size of the quantum decides how it behaves.",
     [
         Scenario("rr_fair", "Fair turns (quantum 2)", "Round Robin", FOUR_EQUAL,
                  "Every process runs within 6 ticks: average response 3.00 (FCFS: 9.00). "
                  "The price: average waiting 15.00 (FCFS: 9.00).", quantum=2),
         Scenario("rr_small", "Quantum too small", "Round Robin", FOUR_EQUAL,
                  "Quantum 1 and switch cost 1: every second tick is a context switch (CS). "
                  "CPU utilisation is only 51%.", quantum=1, cs_cost=1),
         Scenario("rr_large", "Quantum too large", "Round Robin", FOUR_EQUAL,
                  "Quantum 10 is longer than every job, so nobody is interrupted: this is FCFS.", quantum=10),
     ]),
    ("Concurrency and multithreading",
     "One program with three threads. Concurrency: they take turns. Parallelism: they run at the same instant.",
     [
         LabDemo("one_core", "1 core: concurrency", "threads",
                 "Three threads take turns on one core.", cores=1, multithreaded=True),
         LabDemo("two_cores", "2 cores: parallel", "threads",
                 "Two threads run during the same tick.", cores=2, multithreaded=True),
         LabDemo("single_thread", "Single thread: freezes", "threads",
                 "Everything waits while the download does I/O.", cores=1, multithreaded=False),
     ]),
    ("Race condition",
     "Two threads update one shared counter. The result depends on who runs when.",
     [
         LabDemo("race", "Lost update", "race", "Both threads read the same old value.", mutex=False),
         LabDemo("mutex", "Fix it with a mutex", "race", "Only one thread at a time may update.", mutex=True),
     ]),
    ("Deadlock",
     "Mutual exclusion, hold and wait, no preemption, circular wait: all four together.",
     [
         LabDemo("deadlock", "Make a deadlock", "deadlock",
                 "P1 and P2 wait for each other forever.", prevention="none"),
         LabDemo("lock_order", "Prevent it (lock order)", "deadlock",
                 "Both ask for R1 first, so no circle can form.", prevention="circular_wait"),
     ]),
    ("Fault containment",
     "A fault should stay inside the unit that caused it.",
     [
         LabDemo("thread_fault", "Crash a thread", "faults",
                 "The whole process A dies; B and C continue.", action="thread", protection=True),
         LabDemo("bad_write", "Illegal memory write", "faults",
                 "Protection stops C before it can damage B.", action="write", protection=True),
         LabDemo("no_protection", "... without protection", "faults",
                 "C damages B's memory, and B crashes too.", action="write", protection=False),
     ]),
]


def all_demos():
    return [demo for _title, _text, demos in GROUPS for demo in demos]


def find(key):
    for demo in all_demos():
        if demo.key == key:
            return demo
    raise KeyError(key)
