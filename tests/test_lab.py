"""Tests for the Concurrency lab: threads, race condition, deadlock, fault containment, real threads.

Run all tests from the project folder:   python -m unittest -v
"""

import unittest

from core.lab.deadlock import CONDITIONS, DONE, KILLED, PREVENTIONS, DeadlockLab
from core.lab.faults import ALIVE, CRASHED, GOOD, FaultLab
from core.lab.race import RaceLab
from core.lab.real_threads import BackgroundRun, run_counter
from core.lab.threads import ThreadsLab


def run_to_the_end(model, limit=200):
    for _ in range(limit):
        if model.finished or model.stalled:
            return model
        model.step()
    raise AssertionError("the model does not end")


class Threads(unittest.TestCase):

    def test_two_cores_are_faster_than_one(self):
        one = run_to_the_end(ThreadsLab(cores=1, multithreaded=True))
        two = run_to_the_end(ThreadsLab(cores=2, multithreaded=True))
        self.assertEqual((one.time, two.time), (10, 6))
        self.assertEqual(one.idle_core_ticks, 0)             # one core, never idle: the I/O of Download is hidden

    def test_threads_share_memory_and_do_all_the_work(self):
        for cores in (1, 2):
            for multi in (True, False):
                lab = run_to_the_end(ThreadsLab(cores, multi))
                self.assertEqual(lab.memory, {"downloaded": 2, "drawn": 4, "resized": 4})

    def test_a_single_thread_freezes_while_it_waits_for_io(self):
        single = run_to_the_end(ThreadsLab(cores=1, multithreaded=False))
        multi = run_to_the_end(ThreadsLab(cores=1, multithreaded=True))
        self.assertEqual(single.time, 14)
        self.assertEqual(single.idle_core_ticks, 4)          # the CPU waits with nothing to do
        self.assertEqual(single.first_run["UI"], 6)          # the window reacts only after the download
        self.assertEqual(multi.first_run["UI"], 0)
        self.assertLess(multi.time, single.time)

    def test_a_second_core_does_not_help_a_single_thread(self):
        self.assertEqual(run_to_the_end(ThreadsLab(2, False)).time, run_to_the_end(ThreadsLab(1, False)).time)

    def test_every_thread_has_its_own_program_counter(self):
        lab = ThreadsLab(cores=1, multithreaded=True)
        for _ in range(3):
            lab.step()
        self.assertEqual({th.name: th.pc for th in lab.threads}, {"UI": 1, "Download": 2, "Resize": 1})


class RaceCondition(unittest.TestCase):

    def test_automatic_interleaving_loses_updates(self):
        lab = run_to_the_end(RaceLab(mutex=False))
        self.assertEqual((lab.counter, lab.expected, lab.lost), (2, 4, 2))

    def test_one_thread_after_the_other_is_correct_by_luck(self):
        lab = RaceLab(mutex=False)
        while lab.runnable("T1"):
            lab.step_thread("T1")
        while lab.runnable("T2"):
            lab.step_thread("T2")
        self.assertEqual(lab.counter, 4)

    def test_the_classic_interleaving_by_hand(self):
        lab = RaceLab(mutex=False, increments=1)
        for name in ("T1", "T2", "T1", "T2", "T1", "T2"):     # LOAD LOAD ADD ADD STORE STORE
            lab.step_thread(name)
        self.assertEqual((lab.counter, lab.lost), (1, 1))     # two increments, the counter went up by one

    def test_a_mutex_always_gives_the_right_answer(self):
        lab = run_to_the_end(RaceLab(mutex=True))
        self.assertEqual((lab.counter, lab.lost), (4, 0))

    def test_a_mutex_blocks_the_second_thread(self):
        lab = RaceLab(mutex=True)
        lab.step_thread("T1")                                # T1 LOCK
        lab.step_thread("T2")                                # T2 LOCK fails
        self.assertEqual(lab.thread("T2").state, "blocked")
        self.assertFalse(lab.runnable("T2"))
        for _ in range(4):                                   # T1: LOAD ADD STORE UNLOCK
            lab.step_thread("T1")
        self.assertEqual(lab.thread("T2").state, "ready")    # woken by UNLOCK

    def test_every_interleaving_with_a_mutex_is_correct(self):
        # Try every way of choosing T1 or T2 for the next instruction (up to 14 choices).
        for pattern in range(2 ** 14):
            lab = RaceLab(mutex=True)
            for bit in range(14):
                names = [n for n in ("T1", "T2") if lab.runnable(n)]
                if not names:
                    break
                lab.step_thread(names[(pattern >> bit) & 1] if len(names) > 1 else names[0])
            while not lab.finished:
                lab.step()
            self.assertEqual(lab.counter, 4, pattern)


class Deadlock(unittest.TestCase):

    def test_opposite_order_deadlocks_and_all_four_conditions_hold(self):
        lab = run_to_the_end(DeadlockLab("none"))
        self.assertTrue(lab.deadlocked)
        self.assertFalse(lab.finished)
        self.assertEqual(lab.conditions(), {name: True for name in CONDITIONS})
        self.assertEqual(lab.wait_for(), {"P1": ["P2"], "P2": ["P1"]})

    def test_breaking_any_one_condition_prevents_the_deadlock(self):
        for prevention in PREVENTIONS[1:]:
            lab = run_to_the_end(DeadlockLab(prevention))
            self.assertTrue(lab.finished, prevention)
            self.assertEqual([p.state for p in lab.procs], [DONE, DONE], prevention)
            self.assertFalse(lab.deadlocked)

    def test_each_prevention_breaks_its_own_condition(self):
        # While the processes run, the condition that was broken never holds (the others may).
        for prevention in PREVENTIONS[1:]:
            lab = DeadlockLab(prevention)
            seen = set()
            while not lab.finished:
                lab.step()
                seen |= {name for name, holds in lab.conditions().items() if holds}
            self.assertNotIn(prevention, seen)
            self.assertNotEqual(seen, set(CONDITIONS))

    def test_a_deadlock_needs_all_four_at_the_same_moment(self):
        lab = DeadlockLab("none")
        for _ in range(3):                                   # P1 R1, P2 R2, P1 waits for R2
            lab.step()
        c = lab.conditions()
        self.assertTrue(c["hold_and_wait"])
        self.assertFalse(c["circular_wait"])                 # only P1 waits so far: no cycle, no deadlock
        self.assertFalse(lab.deadlocked)

    def test_preemption_takes_the_resource_and_restarts_the_victim(self):
        lab = run_to_the_end(DeadlockLab("no_preemption"))
        self.assertTrue(any("PREEMPTS" in text for _t, _k, text in lab.events))

    def test_recovery_by_killing_a_victim(self):
        lab = run_to_the_end(DeadlockLab("none"))
        victim = lab.victim()
        lab.recover()
        self.assertFalse(lab.deadlocked)
        run_to_the_end(lab)
        self.assertEqual(victim.state, KILLED)
        self.assertEqual([p.state for p in lab.procs if p is not victim], [DONE])
        self.assertEqual(lab.holders, {"R1": [], "R2": []})

    def test_recover_does_nothing_without_a_deadlock(self):
        self.assertEqual(DeadlockLab("none").recover(), [])

    def test_unknown_prevention_is_refused(self):
        with self.assertRaises(ValueError):
            DeadlockLab("hope")


class FaultContainment(unittest.TestCase):

    def test_a_thread_fault_kills_its_whole_process_but_not_the_others(self):
        lab = FaultLab()
        lab.step()
        lab.crash_thread("A2")
        self.assertEqual(lab.process("A").state, CRASHED)    # A1 and A3 shared the memory of A2
        self.assertEqual([p.name for p in lab.alive], ["B", "C"])
        work = {p.name: p.work for p in lab.processes}
        run_to_the_end(lab)
        self.assertGreater(lab.process("B").work, work["B"])  # B and C keep working
        self.assertGreater(lab.process("C").work, work["C"])
        self.assertEqual(lab.process("A").work, work["A"])    # A does not

    def test_a_process_fault_stays_in_the_process(self):
        lab = FaultLab()
        lab.crash_process("B")
        run_to_the_end(lab)
        self.assertEqual([p.state for p in lab.processes], [ALIVE, CRASHED, ALIVE])

    def test_memory_protection_stops_an_illegal_write(self):
        lab = FaultLab(protection=True)
        lab.illegal_write("C", "B")
        run_to_the_end(lab)
        self.assertEqual(lab.process("C").state, CRASHED)    # only the offender
        self.assertEqual(lab.process("B").state, ALIVE)
        self.assertEqual(lab.process("B").memory, GOOD["B"])

    def test_without_protection_the_damage_spreads(self):
        lab = FaultLab(protection=False)
        lab.illegal_write("C", "B")
        self.assertEqual(lab.process("C").state, ALIVE)      # the offender is not even stopped
        run_to_the_end(lab)
        self.assertEqual(lab.process("B").state, CRASHED)    # the victim finds garbage and crashes

    def test_a_planned_fault_happens_at_its_time(self):
        lab = FaultLab()
        lab.schedule("thread", at=3)
        for _ in range(3):
            lab.step()
        self.assertEqual(lab.process("A").state, ALIVE)
        lab.step()
        self.assertEqual(lab.process("A").state, CRASHED)

    def test_the_demo_ends(self):
        self.assertTrue(run_to_the_end(FaultLab()).finished)


class RealThreads(unittest.TestCase):

    def test_with_a_lock_the_result_is_always_exact(self):
        for _ in range(3):
            self.assertEqual(run_counter(use_lock=True, threads=3, increments=200), (600, 600))

    def test_without_a_lock_the_result_is_never_too_high(self):
        # How many updates are lost changes from run to run, so only the impossible is tested.
        value, expected = run_counter(use_lock=False, threads=2, increments=200)
        self.assertLessEqual(value, expected)
        self.assertGreaterEqual(value, 1)

    def test_background_run_finishes_without_blocking(self):
        run = BackgroundRun(use_lock=True, threads=2, increments=50)
        run._thread.join(5)
        self.assertTrue(run.done)
        self.assertEqual(run.result, (100, 100))


if __name__ == "__main__":
    unittest.main()
