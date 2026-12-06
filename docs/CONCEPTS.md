# Concept guide: what to press and what to watch

For every operating-system concept in the project: what it means, which **button** shows it,
what to **watch**, the **numbers** you should see, a likely **exam question**, and where it is in the **code**.

All scheduling buttons are in the **Demos** tab. Press one: the processes are created, the policy and its
settings are chosen, and the simulation starts by itself (Pause / Step / Reset work as usual; a light-blue
banner above the picture says what to watch). The other buttons open the **Concurrency lab** tab.
Every number below is checked by a test (`tests/test_scenarios.py`, `tests/test_lab.py`).

| Concept | Demo buttons | Where |
|---|---|---|
| [Preemptive / non-preemptive](#1-preemptive-and-non-preemptive-scheduling) | SJF vs SRTF, Priority vs Priority (preemptive) | Demos |
| [FCFS](#2-fcfs-first-come-first-served) | Fair outcome, Unfair outcome (convoy) | Demos |
| [SJF](#3-sjf-shortest-job-first) | Fair outcome, Unfair outcome | Demos |
| [SRTF](#4-srtf-shortest-remaining-time-first) | Good outcome, Unfair outcome | Demos |
| [Priority and starvation](#5-priority-scheduling-and-starvation) | Starvation, Fix it with aging | Demos |
| [Round Robin](#6-round-robin) | Fair turns, Quantum too small, Quantum too large | Demos |
| [Concurrency and multithreading](#7-concurrency-and-multithreading) | 1 core, 2 cores, Single thread | Concurrency lab |
| [Race condition](#8-race-condition) | Lost update, Fix it with a mutex | Concurrency lab |
| [Deadlock](#9-deadlock) | Make a deadlock, Prevent it | Concurrency lab |
| [Fault containment](#10-fault-containment) | Crash a thread, Illegal memory write, without protection | Concurrency lab, and **Crash** in the PCB table |

## What "fair" means here

A policy can have a good **average** and still treat one process badly. So the Results tab shows two more numbers:

- **Longest waiting**: the waiting time of the process that waited the most.
- **Waiting spread**: the standard deviation of the waiting times (0 = everybody waited equally long).

We call an outcome **fair** when nobody waits much longer than the others (small longest waiting, small spread)
and **unfair** when one process is pushed far back. Waiting time is the number of ticks a process spends in the READY queue.

---

## 1. Preemptive and non-preemptive scheduling

**Meaning.** A *non-preemptive* policy never takes the CPU away: the running process keeps it until it finishes
or waits for I/O. A *preemptive* policy may interrupt the running process, for example when a more important or shorter
process arrives. Preemption makes the system more responsive, but it costs context switches.

**Press** (Demos, group "Preemptive or non-preemptive"):

1. **SJF (non-preemptive)**, then **SRTF (preemptive)**: same four processes, L(0,8), S1(1,2), S2(2,1), S3(3,2).
2. **Priority**, then **Priority (preemptive)**: the sample "Classic mix".

**Watch.**
- SJF: L keeps the CPU for ticks 0 to 8. SRTF: at t=1 the event log says *"L preempted: RUNNING -> READY"* and S1 runs.
- Average waiting: SJF **5.50**, SRTF **1.75**.
- Priority: P2 (priority 1) arrives at t=2 but waits until t=7. Average response **5.50**.
  Priority (preemptive): P2 runs at once. Average response **3.00**.

**Exam question.** *What is the price of preemption?* More context switches (SRTF 4, SJF 3 here) and, with a real switch cost,
more lost CPU time.

**Code.** `PREEMPTIVE` in every `policies/*.py`; the preemption itself is in `Simulator._schedule` (`core/engine.py`).

---

## 2. FCFS (First-Come, First-Served)

**Meaning.** The ready queue is a plain queue: the process that arrived first runs first, and runs to the end.
Non-preemptive.

**Press** (Demos, group "FCFS"):
- **Fair outcome**: P1 to P4 arrive at 0, 1, 2, 3, each with burst 4.
- **Unfair outcome (convoy)**: the sample "Convoy effect": a long P1 (burst 12) and three tiny processes, all at t=0.

**Watch.**
- Fair: they run in the order they arrived. Waiting times 0, 3, 6, 9. Average 4.50, longest 9. Everybody waits in
  proportion to their place in the queue, and nobody is overtaken.
- Unfair: the three tiny processes wait 12, 14 and 16 ticks behind P1. Average waiting **10.50**, longest **16**.
  This is the **convoy effect**. Run the same workload with SJF: average **2.25**, longest 5.

**Exam question.** *Is FCFS fair?* It is fair in *order* (no process is ever overtaken, so no starvation), but it is
not fair in *waiting time*: a short job can wait very long behind a long one.

**Code.** `policies/fcfs.py` (4 lines of logic).

---

## 3. SJF (Shortest Job First)

**Meaning.** When the CPU is free, the ready process with the shortest next CPU burst goes next. Non-preemptive.
It gives the lowest average waiting time of all non-preemptive policies, but it needs to know the burst length
in advance (a real OS can only estimate it).

**Press** (Demos, group "SJF"):
- **Fair outcome**: P1(0,3), P2(1,3), P3(2,4), P4(3,3): similar jobs.
- **Unfair outcome**: S1(0,2), L(0,8) and then a new short job S2 to S7 (burst 2) every 2 ticks.

**Watch.**
- Fair: average waiting **3.00**, longest 7. The jobs are alike, so nobody is pushed far back.
- Unfair: L is ready from t=0, but whenever the CPU is free a shorter job is waiting. L runs last and waits **14** ticks,
  every short job waits at most **1**. Under FCFS the same L would wait only 2. The *average* (SJF 2.50, FCFS 7.00) looks
  better with SJF, which is why you must also look at the longest waiting time.
  If short jobs kept arriving forever, L would never run: **starvation**.

**Exam question.** *Why is SJF optimal for average waiting time, and what is its weakness?* Putting short jobs first
reduces the waiting of many processes by a little and increases the waiting of one long process by a lot.
The weakness is starvation of long jobs (and the burst length must be known).

**Code.** `policies/sjf.py`; `PCB.next_burst` in `core/pcb.py` (with I/O, SJF compares the *next* CPU burst).

---

## 4. SRTF (Shortest Remaining Time First)

**Meaning.** Preemptive SJF: whenever a process arrives whose burst is shorter than what the running process still
needs, it takes the CPU.

**Press** (Demos, group "SRTF"):
- **Good outcome**: L(0,8), S1(1,2), S2(2,1), S3(3,2).
- **Unfair outcome**: L(0,6), then S1 to S5 (burst 2) arriving at 1, 3, 5, 7, 9.

**Watch.**
- Good: the short jobs get the CPU almost at once. Average waiting **1.75** (SJF on the same jobs: 5.50), average response 0.50.
- Unfair: L starts, is interrupted at t=1, and gets the CPU back only at t=11. L waits **10**; every short job waits **0**.
  With plain SJF the picture is reversed: L waits 0 and the short jobs wait 5 each.

**Exam question.** *How is SRTF different from SJF?* SRTF compares the *remaining* time and may preempt; SJF decides
only when the CPU is free. SRTF gives the best average waiting time of all, and the worst starvation risk for long jobs.

**Code.** `policies/srtf.py`.

---

## 5. Priority scheduling and starvation

**Meaning.** Every process has a priority number; **a lower number is more important** in this program. The most
important ready process runs first. A process with a bad priority can wait forever if better ones keep arriving:
**starvation**. **Aging** fixes it: the longer a process waits, the more its priority improves.

**Press** (Demos, group "Priority scheduling and starvation"):
- **Starvation**: the sample "Starvation and aging" with Priority.
- **Fix it with aging**: the same workload with the Aging box ticked.

**Watch.**
- Starvation: P1 (priority 5) is READY from t=0 but runs last. It waits **17** ticks (longest 17, spread 5.67).
- Aging: in the PCB table the priority of P1 improves while it waits (`5 -> 4 -> 3 -> ...`), and the event log says
  *"Aging: P1 has waited long, priority 5 -> 4"*. P1 now waits **12** ticks. The price: P6 and P7 wait longer, so the
  average rises from 3.14 to **3.86**. Aging trades a little average performance for fairness.

**Exam question.** *How can starvation be prevented?* Aging (raise the priority of waiting processes), or a policy that
guarantees everybody a turn (Round Robin).

**Code.** `policies/priority.py`, `policies/priority_preemptive.py`, `Simulator._age` in `core/engine.py`.

---

## 6. Round Robin

**Meaning.** Every process gets the CPU for at most one **time quantum**, then goes to the back of the ready queue.
Preemptive. Nobody waits long for a *first* turn, so it feels responsive. The quantum decides everything.

**Press** (Demos, group "Round Robin"): four processes, all arriving at t=0, burst 6 each.
- **Fair turns (quantum 2)**
- **Quantum too small**: quantum 1 with a context-switch cost of 1.
- **Quantum too large**: quantum 10.

**Watch.**
- Fair turns: P1, P2, P3, P4 take turns of 2 ticks. Average **response 3.00** (FCFS: 9.00) and the waiting times are
  close together (spread 2.24, FCFS 6.71). The price: average waiting is **15.00** (FCFS: 9.00) because everybody finishes late.
- Too small: every second tick is a dark **CS** block. CPU utilisation falls to **51%** and the run takes 47 ticks instead of 24.
- Too large: the quantum is longer than every job, nobody is interrupted, and the Gantt chart equals FCFS.

**Exam question.** *How do you choose the quantum?* Larger than most CPU bursts (so few switches), but small enough for a good
response time. Too large becomes FCFS; too small is dominated by context-switch overhead.

**Code.** `policies/rr.py` and `Simulator.slice_used` / `quantum`.

---

## 7. Concurrency and multithreading

**Meaning.**
- **Concurrency**: several tasks are in progress during the same period. On one core they *take turns*.
- **Parallelism**: several tasks run at the *same instant*, which needs several cores.
- A **thread** is a unit of execution inside a process. Threads of one process **share** its memory, but each has its
  own program counter and registers. Threads are cheaper to create and switch than processes.

**Press** (Demos, group "Concurrency and multithreading", or the Concurrency lab tab, page "Concurrency & threads"):
**1 core: concurrency**, **2 cores: parallel**, **Single thread: freezes**. The program has three tasks:
Download (1 CPU, 4 ticks of network I/O, 1 CPU), UI (4 CPU) and Resize (4 CPU).

**Watch** (one lane per thread; green = on a core, orange = waiting for I/O, light blue = ready but no core).
- 1 core: the lanes take turns. While Download waits for the network (orange), the core is used by the others and is
  **never idle**. All done at t = **10**.
- 2 cores: two lanes are green in the same tick. All done at t = **6**.
- Single thread (untick "Multithreaded"): while the download waits, **nothing** runs: the core is idle for **4** ticks,
  the UI first gets the CPU at t = **6** (multithreaded: t = 0), and it ends at t = **14**. A second core does not help a single thread.
- The line "shared memory: downloaded, drawn, resized" is one set of counters that all threads update: shared memory.

**Exam question.** *Why use threads?* To keep the program responsive and to hide I/O waits (and to use several cores).
The price: shared memory needs synchronization (see race conditions).

**Code.** `core/lab/threads.py`, `gui/lab/threads_page.py`.

---

## 8. Race condition

**Meaning.** A race condition is a bug whose result depends on the timing of threads that share data without
synchronization. `counter += 1` is really three steps (LOAD, ADD, STORE). If two threads interleave them, both load the
same old value and one update is **lost**. The cure is **mutual exclusion**: a **mutex** (lock) lets only one thread
into the *critical section* (LOAD, ADD, STORE) at a time.

**Press** (Demos, group "Race condition", or lab page "Race condition"):
- **Lost update**: Start (the threads alternate: the worst case).
- **Fix it with a mutex**.
- In the lab: **Step T1** and **Step T2** to choose the interleaving yourself; **Real threads, no lock** / **+ lock** for
  real Python threads.

**Watch.**
- Lost update: each thread adds 1 twice, so the answer should be **4**. Both threads LOAD 0, both ADD, both STORE 1: the
  event log shows *"update is LOST"*. Final counter **2**, lost updates **2**.
- Try it by hand: run T1 to the end and then T2: the answer is 4. The bug is invisible if the threads happen not to interleave,
  which is why race conditions are hard to find.
- Mutex: T2's `LOCK` fails, T2 turns **BLOCKED**, and wakes after T1's `UNLOCK`. The final counter is always **4**
  (a test tries every way of choosing who runs next for the first 14 instructions: 16,384 orders).
- Real threads: without a lock about half of 1000 updates are usually lost, and the number changes on every press.
  With a lock it is always 1000 of 1000. This is the only non-deterministic part of the program.

**Exam question.** *What are the three requirements of a critical-section solution?* Mutual exclusion, progress, bounded waiting.

**Code.** `core/lab/race.py`, `core/lab/real_threads.py`, `gui/lab/race_page.py`.

---

## 9. Deadlock

**Meaning.** A set of processes is deadlocked when each waits for a resource held by another, so none can ever continue.
It needs **all four** conditions (Coffman):

| Condition | Meaning | In the demo |
|---|---|---|
| Mutual exclusion | a resource has only one user at a time | R1 and R2 are exclusive |
| Hold and wait | a process holds one resource while it waits for another | P1 holds R1 and waits for R2 |
| No preemption | a resource cannot be taken away from its holder | only the holder can release it |
| Circular wait | a cycle of processes, each waiting for the next | P1 waits for P2, P2 waits for P1 |

**Press** (Demos, group "Deadlock", or lab page "Deadlock"):
- **Make a deadlock**: P1 takes R1 then R2; P2 takes R2 then R1.
- **Prevent it (lock order)**.
- In the lab, under "Break:", choose **one condition to break**, then press Start: *Mutual exclusion*, *Hold and wait*,
  *No preemption*, *Circular wait*. **Recover: kill a victim** appears when a deadlock exists.

**Watch.**
- With "Nothing": the red circles light up as the situation develops. Mutual exclusion and no preemption are true as soon as
  P1 holds R1; hold and wait when P1 starts to wait for R2. After 3 steps there is still no cycle, so there is **no deadlock yet**. At t=4 the cycle closes and the log says *"DEADLOCK"*; the clock stops. The graph shows
  `R1 -> P1 -> R2 -> P2 -> R1`.
- Break **mutual exclusion**: both processes may use a resource at once (like a read-only file). Both finish.
- Break **hold and wait**: each process asks for R1 and R2 *together* and holds nothing while it waits.
- Break **no preemption**: when P2 asks for R1 and the holder P1 is itself blocked, the OS *takes R1 away* and P1 restarts later.
- Break **circular wait**: both ask for R1 first, then R2 (a fixed order). One waits for the other, but no cycle can form.
  This is the technique real programs use (lock ordering).
- Recover: the OS terminates the victim (the process that has done the least work); its resources are freed and the other finishes.

**Exam question.** *Prevention, avoidance, detection: what is the difference?* Prevention breaks one condition in advance
(this demo). Avoidance (Banker's algorithm) grants a request only if the system stays in a safe state. Detection and
recovery let deadlocks happen, find the cycle (this demo's wait-for graph) and terminate or roll back a victim.

**Code.** `core/lab/deadlock.py` (`conditions()`, `has_cycle()`, `recover()`), `gui/lab/deadlock_page.py`.

---

## 10. Fault containment

**Meaning.** A fault (a crash, an illegal memory access) should damage only the part of the system that caused it.
- The **process** is the unit of containment: it has a private address space, so a crash in B does not touch A or C.
- **Threads** of one process share memory, so a fault in one thread takes down the whole process.
- **Memory protection** (the MMU) stops a process from writing into another process's memory.

**Press**:
- Demos, group "Fault containment": **Crash a thread**, **Illegal memory write**, **... without protection**
  (the lab page "Fault containment" has the same, plus **Crash process B** and the **Memory protection** checkbox).
- In the Simulation tab: let a process run, select its row and press **Crash**. Only the RUNNING process can crash.

**Watch.**
- Crash a thread: A has three threads A1 to A3. A2 faults and **all of A dies**, but B and C keep counting up their work.
- Illegal memory write (protection on): C writes into B's memory, the protection traps it, **only C** is terminated
  and B's memory is unchanged.
- Without protection: the write succeeds, B's memory shows `666  DAMAGED`, and one tick later B finds garbage and crashes:
  one fault spread to a second process.
- In the Simulation tab: the Crash button logs *"FAULT in P2 ... The fault is contained: N other process(es) are not affected"*.
  The process is TERMINATED ("crashed at 3"), its saved context is kept, the others continue to the end, and it is left out of
  the averages (like a killed process).

**Exam question.** *Why are processes better isolated than threads?* Separate address spaces: a bad write or crash stays
inside one process. Threads trade that isolation for cheap sharing.

**Code.** `core/lab/faults.py`, `Simulator.crash` in `core/engine.py`, `gui/lab/faults_page.py`.

---

## A ten-minute demo order

1. **Demos -> FCFS: Unfair outcome**: the convoy. Open Results: longest waiting 16.
2. **SJF: Unfair outcome**: the average is better, but L waits 14. Show "Longest waiting" in the Results tab.
3. **SRTF: Good outcome**, then **Preemptive vs non-preemptive**: the preempt event in the log.
4. **Priority: Starvation**, then **Fix it with aging**.
5. **Round Robin**: fair turns, then too small (the CS blocks).
6. **Concurrency lab**: threads (1 core, 2 cores), race (lost update, then the mutex).
7. **Deadlock**: make it, read the four conditions, break each one.
8. **Fault containment**: crash a thread, then the memory-protection demo.

## Limits of the simulation

- One CPU in the scheduler (the thread demo adds a second core); one I/O operation per process; no memory management.
- The lab pages are simulations, so they behave the same every time. Only the "Real threads" buttons use Python threads, and
  Python's GIL makes how often updates are lost depend on the computer.
- Burst times are known in advance. A real OS cannot know them and must estimate (for example by exponential averaging).
- The deadlock demo has one instance of each resource and two processes; Banker's algorithm (avoidance) is not simulated.
