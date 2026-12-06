"""Concurrency and multithreading: a timeline with one lane per thread."""

import tkinter as tk
from tkinter import ttk

from core.lab.threads import ThreadsLab
from gui import theme
from gui.lab.base import LabPage

CELL = 34
LANE = 36                   # height of one lane
LEFT = 170

# timeline symbol -> (fill colour, text in the cell)
SYMBOLS = {
    "1": (theme.STATE_COLORS["RUNNING"], "core 1"),
    "2": ("#0E7C86", "core 2"),
    "io": (theme.STATE_COLORS["WAITING"], "I/O"),
    "ready": ("#DCE6F8", "wait"),
    "done": ("#EEF1F5", ""),
}


class ThreadsPage(LabPage):
    def __init__(self, parent):
        super().__init__(parent, (
            "One program (one process) with three tasks. As threads they share the memory of the process, but each "
            "has its own program counter (PC). With ONE core the threads take turns: concurrency. With TWO cores "
            "two threads run at the same instant: parallelism. Untick 'Multithreaded' to see one thread do "
            "everything: the program freezes while the download waits for the network."))
        self.cores = tk.IntVar(value=1)
        self.multithreaded = tk.BooleanVar(value=True)
        ttk.Label(self.options, text="CPU cores:").pack(side="left")
        for n in (1, 2):
            ttk.Radiobutton(self.options, text=str(n), value=n, variable=self.cores, command=self.reset
                            ).pack(side="left", padx=(6, 0))
        ttk.Checkbutton(self.options, text="Multithreaded", variable=self.multithreaded, command=self.reset
                        ).pack(side="left", padx=(24, 0))
        self.reset()

    def new_model(self):
        return ThreadsLab(self.cores.get(), self.multithreaded.get())

    def apply_options(self, cores=1, multithreaded=True, **_):
        self.cores.set(cores)
        self.multithreaded.set(multithreaded)

    def summary_text(self):
        m = self.model
        if not m.finished:
            return "Shared memory:  " + ",  ".join(f"{k} = {v}" for k, v in m.memory.items())
        ui = m.first_run.get("UI")
        return (f"Done at t = {m.time}.  The window (UI) first got the CPU at t = {ui}.  "
                f"Core time wasted: {m.idle_core_ticks} tick(s).")

    def draw(self):
        c, m = self.canvas, self.model
        c.delete("all")
        if m is None:
            return
        self.text(14, 18, "Process: photo application", font="bold")
        self.text(14, 40, "shared memory:  " + ",  ".join(f"{k} = {v}" for k, v in m.memory.items()),
                  color=theme.MUTED, font="small")
        y = 66
        for t in range(0, max(len(m.threads[0].lane), 1)):
            self.text(LEFT + t * CELL + CELL / 2, y - 8, str(t), color=theme.MUTED, font="small", anchor="center")
        for th in m.threads:
            self.text(14, y + 10, th.name, font="bold")
            self.text(14, y + 28, f"PC = {th.pc} / {len(th.program)}", color=theme.MUTED, font="small")
            for t, symbol in enumerate(th.lane):
                fill, label = SYMBOLS[symbol]
                x = LEFT + t * CELL
                c.create_rectangle(x, y, x + CELL - 2, y + LANE, fill=fill, outline=theme.PANEL)
                if label:
                    c.create_text(x + CELL / 2 - 1, y + LANE / 2, text=label, font=theme.FONTS["small"],
                                  fill=theme.text_on(fill))
            y += LANE + 8
        legend = [("core 1", "1"), ("core 2", "2"), ("waiting for I/O (no core needed)", "io"),
                  ("ready, waiting for a core", "ready")]
        x = 14
        y += 8
        for label, symbol in legend:
            c.create_rectangle(x, y, x + 14, y + 14, fill=SYMBOLS[symbol][0], outline=theme.LINE)
            self.text(x + 20, y + 7, label, color=theme.MUTED, font="small")
            x += 40 + len(label) * 6
