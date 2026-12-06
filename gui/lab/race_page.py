"""Race condition: two threads, one shared counter, and the user chooses who runs next."""

import tkinter as tk
from tkinter import ttk

from core.lab.race import RaceLab
from core.lab.real_threads import BackgroundRun
from gui import theme
from gui.lab.base import LabPage

STATE_COLOR = {"ready": theme.STATE_COLORS["READY"], "blocked": theme.STATE_COLORS["WAITING"],
               "done": theme.STATE_COLORS["TERMINATED"]}


class RacePage(LabPage):
    def __init__(self, parent):
        super().__init__(parent, (
            "`counter += 1` is three CPU steps: LOAD the counter into a register, ADD 1, STORE it back. "
            "Each thread adds 1 twice, so the correct result is 4. Press 'Step T1' and 'Step T2' to choose the "
            "interleaving yourself, or press Start for the worst case (the threads alternate). With the mutex the "
            "three steps cannot be interrupted by the other thread."))
        self.mutex = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.options, text="Use a mutex", variable=self.mutex, command=self.reset).pack(side="left")
        self.t1 = ttk.Button(self.options, text="Step T1", command=lambda: self.manual("T1"))
        self.t1.pack(side="left", padx=(20, 4))
        self.t2 = ttk.Button(self.options, text="Step T2", command=lambda: self.manual("T2"))
        self.t2.pack(side="left")
        self._real = None
        self._real_job = None
        self.real_label = ttk.Label(self.options, style="Muted.TLabel")
        self.real_label.pack(side="right")
        ttk.Button(self.options, text="Real threads + lock", command=lambda: self.run_real(True)
                   ).pack(side="right", padx=(4, 10))
        ttk.Button(self.options, text="Real threads, no lock", command=lambda: self.run_real(False)
                   ).pack(side="right", padx=4)
        self.reset()

    def new_model(self):
        return RaceLab(self.mutex.get())

    def apply_options(self, mutex=False, **_):
        self.mutex.set(mutex)

    def manual(self, name):
        self._stop_clock()
        self.log.add(self.model.step_thread(name))
        self.refresh()

    def show_options(self):
        for button, name in ((self.t1, "T1"), (self.t2, "T2")):
            button.configure(state="normal" if self.model.runnable(name) else "disabled")

    def summary_text(self):
        m = self.model
        text = f"counter = {m.counter}      expected at the end: {m.expected}      lost updates so far: {m.lost}"
        if m.finished:
            text += "      RACE CONDITION!" if m.counter != m.expected else "      correct"
        return text

    # ------------------------------------------------------------------ real threads

    def run_real(self, use_lock):
        """Start real Python threads in the background. The window is only touched from here, never by them."""
        if self._real is not None and not self._real.done:
            return
        self._real = BackgroundRun(use_lock)
        self.real_label.configure(text="running real threads ...")
        self._poll_real(use_lock)

    def _poll_real(self, use_lock):
        if not self._real.done:
            self._real_job = self.after(50, lambda: self._poll_real(use_lock))
            return
        value, expected = self._real.result
        how = "with a lock" if use_lock else "without a lock"
        self.real_label.configure(text=f"Real threads {how}: {value} of {expected}  ({expected - value} lost)"
                                       + ("" if use_lock else ". It changes every time you run it."))

    def destroy(self):
        if self._real_job is not None:
            self.after_cancel(self._real_job)
        super().destroy()

    # ------------------------------------------------------------------ drawing

    def draw(self):
        c, m = self.canvas, self.model
        c.delete("all")
        if m is None:
            return
        width = max(c.winfo_width(), 560)
        middle = width / 2
        line = 16                                            # height of one instruction line
        # the shared counter, between the two threads
        self.box(middle - 70, 30, middle + 70, 100, fill="#F5F7FA")
        self.text(middle, 46, "shared counter", color=theme.MUTED, font="small", anchor="center")
        self.text(middle, 76, str(m.counter), color=theme.ACCENT, font="big", anchor="center")
        if m.mutex:
            holder = m.holder.name if m.holder else "free"
            self.text(middle, 120, f"mutex: {holder}", color=theme.STATE_COLORS["WAITING"], font="bold",
                      anchor="center")
        for i, th in enumerate(m.threads):
            x = 14 if i == 0 else middle + 90
            w = middle - 104
            self.box(x, 12, x + w, 12 + 40 + line * len(th.ops) + 26)
            self.text(x + 12, 30, th.name, font="bold")
            self.text(x + w - 12, 30, th.state.upper(), color=STATE_COLOR[th.state], font="small_bold", anchor="e")
            for j, op in enumerate(th.ops):
                y = 56 + line * j
                if j == th.pc and th.state != "done":
                    c.create_rectangle(x + 6, y - 8, x + w - 6, y + 8, fill="#E6EEFC", outline="")
                    self.text(x + 14, y, "\u25B6", color=theme.ACCENT, font="small")
                self.text(x + 34, y, op, font="mono")
            reg = "-" if th.reg is None else th.reg
            self.text(x + 12, 56 + line * len(th.ops) + 10, f"register = {reg}", color=theme.MUTED, font="small")
