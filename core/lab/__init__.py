"""The Concurrency lab: small step-by-step models of concurrency, threads, races, deadlock and faults.

Like the rest of `core/`, nothing here knows that a window exists. Every model has the same shape:

    model.step()        one tick (or one instruction); returns the new events
    model.events        the event log: (time, kind, text), the same format as core/engine.py
    model.time          number of ticks so far
    model.finished      True when nothing more can happen
    model.stalled       True when it can only go on if the user does something (e.g. a deadlock)

The models are deterministic simulations, so a demo behaves the same every time.
The only exception is core/lab/real_threads.py, which uses real Python threads on purpose.
"""
