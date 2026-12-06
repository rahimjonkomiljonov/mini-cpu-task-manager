"""Deadlock: a resource graph, the four conditions as a checklist, and one button per way to prevent it."""

import tkinter as tk
from tkinter import ttk

from core.lab.deadlock import CONDITIONS, DeadlockLab
from gui import theme
from gui.lab.base import LabPage

CONDITION_TEXT = {
    "mutual_exclusion": ("1. Mutual exclusion", "a resource has only one user at a time"),
    "hold_and_wait": ("2. Hold and wait", "it holds one resource and waits for another"),
    "no_preemption": ("3. No preemption", "nobody can take a resource away from its holder"),
    "circular_wait": ("4. Circular wait", "P1 waits for P2 and P2 waits for P1"),
}
PREVENTION_TEXT = {
    "none": "Nothing (deadlock)",
    "mutual_exclusion": "Mutual exclusion",
    "hold_and_wait": "Hold and wait",
    "no_preemption": "No preemption",
    "circular_wait": "Circular wait",
}


def op_text(op):
    """An instruction as one short line: ('request', 'R1') -> 'request R1'."""
    if op[0] == "work":
        return "work"
    resources = "+".join(op[1]) if isinstance(op[1], tuple) else op[1]
    return f"{'release' if op[0] == 'release' else 'request'} {resources}"


POSITIONS = {"P1": (80, 120), "P2": (330, 120), "R1": (205, 40), "R2": (205, 200)}
RADIUS = 30


class DeadlockPage(LabPage):
    def __init__(self, parent):
        super().__init__(parent, (
            "P1 takes R1 then R2. P2 takes R2 then R1. A deadlock needs all four conditions at the same time; "
            "press Start with 'Nothing' to watch them light up one by one. Then choose the condition to BREAK "
            "and press Start again: the deadlock never happens. In a real deadlock the only way out is to "
            "terminate a victim (Recover)."))
        self.prevention = tk.StringVar(value="none")
        ttk.Label(self.options, text="Break:").pack(side="left")
        for key, label in PREVENTION_TEXT.items():
            ttk.Radiobutton(self.options, text=label, value=key, variable=self.prevention, command=self.reset
                            ).pack(side="left", padx=(8, 0))
        self.recover_button = ttk.Button(self.options, text="Recover: kill a victim", command=self.recover)
        self.recover_button.pack(side="right")
        self.reset()

    def new_model(self):
        return DeadlockLab(self.prevention.get())

    def apply_options(self, prevention="none", **_):
        self.prevention.set(prevention)

    def recover(self):
        self._stop_clock()
        self.log.add(self.model.recover())
        self.refresh()

    def show_options(self):
        self.recover_button.configure(state="normal" if self.model.deadlocked else "disabled")

    def summary_text(self):
        m = self.model
        if m.deadlocked:
            return "DEADLOCK: nobody can continue. Press Recover."
        if m.finished:
            states = " and ".join(f"{p.name} {p.state}" for p in m.procs)
            return f"No deadlock: {states}."
        return "Running ..."

    def draw(self):
        c, m = self.canvas, self.model
        c.delete("all")
        if m is None:
            return
        red = theme.MANAGE_COLOR
        # --- the graph ---
        waiting_color = red if m.deadlocked else theme.STATE_COLORS["WAITING"]
        for p in m.procs:                                    # a resource a process holds: R -> P
            for r in p.held:
                self._arrow(r, p.name, theme.STATE_COLORS["RUNNING"], dash=None, label="held by")
            for r in p.wants:                                # a resource it waits for: P -> R
                self._arrow(p.name, r, waiting_color, dash=(5, 3), label="waits for")
        for name in ("P1", "P2"):
            x, y = POSITIONS[name]
            proc = m.proc(name)
            fill = {"ready": theme.STATE_COLORS["READY"], "blocked": waiting_color, "done": theme.STATE_COLORS["TERMINATED"],
                    "killed": "#7B8794"}[proc.state]
            c.create_oval(x - RADIUS, y - RADIUS, x + RADIUS, y + RADIUS, fill=fill, outline="")
            self.text(x, y - 6, name, color="#FFFFFF", font="bold", anchor="center")
            self.text(x, y + 12, proc.state, color="#FFFFFF", font="small", anchor="center")
        for name in ("R1", "R2"):
            x, y = POSITIONS[name]
            users = ", ".join(p.name for p in m.holders[name])
            c.create_rectangle(x - 34, y - 20, x + 34, y + 20, fill="#F5F7FA", outline=theme.TEXT, width=2)
            self.text(x, y - 6, name, font="bold", anchor="center")
            self.text(x, y + 9, users or "free", color=theme.MUTED, font="small", anchor="center")
        # --- the four conditions ---
        holds = m.conditions()
        x0 = 395
        self.text(x0, 18, "Deadlock conditions", font="bold")
        for i, key in enumerate(CONDITIONS):
            y = 46 + i * 36
            title, text = CONDITION_TEXT[key]
            c.create_oval(x0, y - 9, x0 + 18, y + 9, fill=red if holds[key] else "#D5DCE6", outline="")
            self.text(x0 + 28, y - 7, title, font="bold")
            self.text(x0 + 28, y + 10, text, color=theme.MUTED, font="small")
        # --- the programs ---
        y = 188
        for i, p in enumerate(m.procs):
            x = x0 + 14 + i * 140
            self.text(x, y, p.name, font="bold")
            for j, op in enumerate(p.ops):
                label = op_text(op)
                line = y + 16 + j * 15
                if j == p.pc and p.state not in ("done", "killed"):
                    self.text(x - 2, line, "▶", color=theme.ACCENT, font="small", anchor="e")
                self.text(x + 6, line, label, font="mono")

    def _arrow(self, source, target, color, dash, label):
        (x1, y1), (x2, y2) = POSITIONS[source], POSITIONS[target]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        # shorten the line so that the arrow starts and ends at the shapes, and shift it sideways
        # so that "held by" and "waits for" between the same two shapes do not lie on top of each other
        sx, sy = -uy * 7, ux * 7
        a = (x1 + ux * 36 + sx, y1 + uy * 36 + sy)
        b = (x2 - ux * 36 + sx, y2 - uy * 36 + sy)
        self.canvas.create_line(*a, *b, fill=color, width=2, arrow=tk.LAST, dash=dash)
        self.text((a[0] + b[0]) / 2 + sx * 1.8, (a[1] + b[1]) / 2 + sy * 1.8, label, color=color, font="small",
                  anchor="center")
