"""Tests for the demo buttons: every scheduling demo must show what its text claims.

Run all tests from the project folder:   python -m unittest -v
"""

import unittest

from core import metrics, scenarios
from core.engine import Simulator
from policies import POLICIES


def run(key, **override):
    """Run one scheduling demo to the end (optionally with another policy or other settings)."""
    demo = scenarios.find(key)
    settings = {"quantum": demo.quantum, "cs_cost": demo.cs_cost, "aging": demo.aging}
    policy = override.pop("policy", demo.policy)
    settings.update(override)
    return Simulator(demo.build(), POLICIES[policy], **settings).run_all()


def waits(sim):
    return {p.pid: p.waited for p in sim.processes}


class EveryDemo(unittest.TestCase):

    def test_every_scheduling_demo_finishes_with_every_policy(self):
        for demo in scenarios.all_demos():
            if isinstance(demo, scenarios.LabDemo):
                continue
            for policy in POLICIES.values():
                sim = Simulator(demo.build(), policy, demo.quantum, demo.cs_cost, demo.aging).run_all()
                self.assertTrue(sim.finished, f"{demo.key} with {policy.NAME}")

    def test_keys_are_unique(self):
        keys = [demo.key for demo in scenarios.all_demos()]
        self.assertEqual(len(keys), len(set(keys)))

    def test_lab_demos_point_to_a_real_page(self):
        pages = {"threads", "race", "deadlock", "faults"}
        for demo in scenarios.all_demos():
            if isinstance(demo, scenarios.LabDemo):
                self.assertIn(demo.page, pages, demo.key)


class FcfsFairAndUnfair(unittest.TestCase):

    def test_fcfs_fair(self):
        sim = run("fcfs_fair")
        m = metrics.summary(sim)
        self.assertEqual(waits(sim), {"P1": 0, "P2": 3, "P3": 6, "P4": 9})
        self.assertAlmostEqual(m["avg_waiting"], 4.5)
        self.assertEqual(m["max_waiting"], 9)

    def test_fcfs_convoy_is_unfair_and_sjf_fixes_it(self):
        fcfs, sjf = run("fcfs_unfair"), run("fcfs_unfair", policy="SJF")
        self.assertAlmostEqual(metrics.summary(fcfs)["avg_waiting"], 10.5)
        self.assertEqual(metrics.summary(fcfs)["max_waiting"], 16)
        self.assertAlmostEqual(metrics.summary(sjf)["avg_waiting"], 2.25)
        self.assertEqual(metrics.summary(sjf)["max_waiting"], 5)


class SjfFairAndUnfair(unittest.TestCase):

    def test_sjf_fair(self):
        m = metrics.summary(run("sjf_fair"))
        self.assertAlmostEqual(m["avg_waiting"], 3.0)
        self.assertEqual(m["max_waiting"], 7)

    def test_sjf_unfair_the_long_job_is_passed_again_and_again(self):
        sjf, fcfs = waits(run("sjf_unfair")), waits(run("sjf_unfair", policy="FCFS"))
        self.assertEqual(sjf["L"], 14)
        self.assertTrue(all(w <= 1 for pid, w in sjf.items() if pid != "L"))
        self.assertEqual(fcfs["L"], 2)                       # under FCFS the long job is not starved
        # ... and SJF still wins on the average, which is why it looks good on paper
        self.assertLess(metrics.summary(run("sjf_unfair"))["avg_waiting"],
                        metrics.summary(run("sjf_unfair", policy="FCFS"))["avg_waiting"])


class SrtfAndPreemption(unittest.TestCase):

    def test_srtf_good_case(self):
        self.assertAlmostEqual(metrics.summary(run("srtf_fair"))["avg_waiting"], 1.75)
        self.assertAlmostEqual(metrics.summary(run("sjf_np"))["avg_waiting"], 5.5)

    def test_srtf_interrupts_the_long_job_and_sjf_does_not(self):
        self.assertEqual(run("sjf_np").gantt_blocks()[0], ("L", 0, 8))
        self.assertEqual(run("srtf_p").gantt_blocks()[:2], [("L", 0, 1), ("S1", 1, 3)])

    def test_srtf_unfair(self):
        srtf = waits(run("srtf_unfair"))
        self.assertEqual(srtf["L"], 10)
        self.assertTrue(all(w == 0 for pid, w in srtf.items() if pid != "L"))
        sjf = waits(run("srtf_unfair", policy="SJF"))
        self.assertEqual(sjf["L"], 0)
        self.assertTrue(all(w == 5 for pid, w in sjf.items() if pid != "L"))

    def test_priority_preemptive_responds_faster(self):
        self.assertAlmostEqual(metrics.summary(run("prio_np"))["avg_response"], 5.5)
        self.assertAlmostEqual(metrics.summary(run("prio_p"))["avg_response"], 3.0)


class PriorityStarvation(unittest.TestCase):

    def test_starvation_and_aging(self):
        starved, aged = run("starvation"), run("aging")
        self.assertEqual(waits(starved)["P1"], 17)
        self.assertEqual(waits(aged)["P1"], 12)
        self.assertAlmostEqual(metrics.summary(starved)["avg_waiting"], 22 / 7)       # 3.14
        self.assertAlmostEqual(metrics.summary(aged)["avg_waiting"], 27 / 7)          # 3.86
        self.assertLess(metrics.summary(aged)["max_waiting"], metrics.summary(starved)["max_waiting"])


class RoundRobinDemos(unittest.TestCase):

    def test_fair_turns_cost_waiting_time(self):
        rr, fcfs = metrics.summary(run("rr_fair")), metrics.summary(run("rr_fair", policy="FCFS"))
        self.assertAlmostEqual(rr["avg_response"], 3.0)
        self.assertAlmostEqual(fcfs["avg_response"], 9.0)
        self.assertAlmostEqual(rr["avg_waiting"], 15.0)
        self.assertAlmostEqual(fcfs["avg_waiting"], 9.0)
        self.assertLess(rr["waiting_spread"], fcfs["waiting_spread"])      # ... but the waiting is shared evenly

    def test_a_small_quantum_with_switch_cost_wastes_the_cpu(self):
        m = metrics.summary(run("rr_small"))
        self.assertEqual(round(m["cpu_utilisation"]), 51)
        self.assertEqual(m["context_switches"], 23)

    def test_a_large_quantum_is_fcfs(self):
        self.assertEqual(run("rr_large").gantt, run("rr_large", policy="FCFS").gantt)


class FairnessMetrics(unittest.TestCase):

    def test_spread_is_zero_when_everybody_waits_equally(self):
        from core.pcb import PCB
        sim = Simulator([PCB("A", 0, 1), PCB("B", 5, 1)], POLICIES["FCFS"]).run_all()
        self.assertEqual(metrics.summary(sim)["max_waiting"], 0)
        self.assertEqual(metrics.summary(sim)["waiting_spread"], 0)

    def test_no_finished_process_means_no_value(self):
        sim = Simulator([], POLICIES["FCFS"])
        self.assertIsNone(metrics.summary(sim)["max_waiting"])
        self.assertIsNone(metrics.summary(sim)["waiting_spread"])


if __name__ == "__main__":
    unittest.main()
