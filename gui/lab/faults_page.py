"""Fault containment: which part of the system does a fault damage?"""

import tkinter as tk
from tkinter import ttk

from core.lab.faults import ALIVE, GOOD, FaultLab
from gui import theme
from gui.lab.base import LabPage


class FaultsPage(LabPage):
    def __init__(self, parent):
        super().__init__(parent, (
            "A is one process with three threads: threads share ONE memory. B and C are separate processes with "
            "private memory. A fault in a thread takes down its whole process, but the other processes keep "
            "working: the process is the unit of fault containment. An illegal write into another process's memory "
            "is stopped by memory protection; switch protection off to see the damage spread."))
        self.protection = tk.BooleanVar(value=True)
        self._planned = None
        ttk.Checkbutton(self.options, text="Memory protection", variable=self.protection, command=self.reset
                        ).pack(side="left")
        self.buttons = [
            ttk.Button(self.options, text="Crash thread A2", command=lambda: self.do("crash_thread", "A2")),
            ttk.Button(self.options, text="Crash process B", command=lambda: self.do("crash_process", "B")),
            ttk.Button(self.options, text="C writes into B's memory", command=lambda: self.do("illegal_write")),
        ]
        for i, button in enumerate(self.buttons):
            button.pack(side="left", padx=(20 if i == 0 else 4, 0))
        self.reset()

    def new_model(self):
        return FaultLab(self.protection.get())

    def apply_options(self, action=None, protection=True, **_):
        self.protection.set(protection)
        self._planned = action

    def play(self, **options):
        self._planned = None
        self.apply_options(**options)
        self.reset()
        if self._planned:
            self.model.schedule(self._planned, at=3)
        self.start_pause()

    def do(self, method, *args):
        self._stop_clock()
        self.log.add(self._call(method, *args))
        self.refresh()

    def _call(self, method, *args):
        first = len(self.model.events)
        getattr(self.model, method)(*args)
        return self.model.events[first:]

    def show_options(self):
        state = "disabled" if self.model.finished else "normal"
        for button in self.buttons:
            button.configure(state=state)

    def summary_text(self):
        m = self.model
        alive = ", ".join(p.name for p in m.alive) or "nobody"
        return f"Still running: {alive}"

    def draw(self):
        c, m = self.canvas, self.model
        c.delete("all")
        if m is None:
            return
        width = max(c.winfo_width(), 560)
        w = (width - 4 * 14) / 3
        for i, p in enumerate(m.processes):
            x = 14 + i * (w + 14)
            alive = p.state == ALIVE
            color = theme.STATE_COLORS["RUNNING"] if alive else theme.MANAGE_COLOR
            self.box(x, 12, x + w, max(c.winfo_height(), 250) - 12, fill="#FFFFFF" if alive else "#FBEAEC",
                     outline=color)
            self.text(x + 12, 34, f"Process {p.name}", font="bold")
            self.text(x + w - 12, 34, "RUNNING" if alive else "CRASHED", color=color, font="small_bold", anchor="e")
            y = 50
            for th in p.threads:
                fill = theme.PROCESS_COLORS[i] if alive else "#C9CED6"
                c.create_rectangle(x + 12, y, x + w - 12, y + 26, fill=fill, outline="")
                self.text(x + 22, y + 13, th.name, color=theme.text_on(fill), font="bold")
                self.text(x + w - 22, y + 13, f"work {th.work}", color=theme.text_on(fill), font="small", anchor="e")
                y += 30
            if len(p.threads) > 1:
                self.text(x + 12, y + 6, "these threads share one memory", color=theme.MUTED, font="small")
            y = 160
            damaged = p.memory != GOOD[p.name]
            c.create_rectangle(x + 12, y, x + w - 12, y + 46, fill="#FCEFD6" if damaged else "#F5F7FA",
                               outline=theme.MANAGE_COLOR if damaged else theme.LINE, width=2 if damaged else 1)
            self.text(x + w / 2, y + 14, f"memory of {p.name}", color=theme.MUTED, font="small", anchor="center")
            self.text(x + w / 2, y + 32, f"{p.memory}" + ("   DAMAGED" if damaged else ""),
                      color=theme.MANAGE_COLOR if damaged else theme.TEXT, font="bold", anchor="center")
            if not alive:
                self.text(x + 12, y + 62, p.reason, color=theme.MANAGE_COLOR, font="small")
