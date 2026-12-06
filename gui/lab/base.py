"""The base of every Concurrency-lab page: a toolbar (Start / Step / Reset), a drawing, an event log.

A page owns one model from `core/lab/`. The model does all the work; the page only calls model.step()
and draws what the model says, in the same way as the main window does for the scheduler.
"""

import tkinter as tk
from tkinter import ttk

from gui import theme
from gui.pcb_table import EventLog


class LabPage(ttk.Frame):
    DELAY_MS = 700                  # time between two automatic steps

    def __init__(self, parent, explanation):
        super().__init__(parent, padding=10)
        self.model = None
        self.running = False
        self._timer = None

        bar = ttk.Frame(self)
        bar.pack(fill="x")
        self.start_button = ttk.Button(bar, text="Start", style="Accent.TButton", width=9, command=self.start_pause)
        self.start_button.pack(side="left")
        self.step_button = ttk.Button(bar, text="Step", width=7, command=self.step)
        self.step_button.pack(side="left", padx=4)
        ttk.Button(bar, text="Reset", width=7, command=self.reset).pack(side="left")
        self.clock = ttk.Label(bar, text="t = 0", style="Clock.TLabel")
        self.clock.pack(side="right")
        self.options = ttk.Frame(self)               # each page puts its own controls here
        self.options.pack(fill="x", pady=(8, 0))

        ttk.Label(self, text=explanation, style="Muted.TLabel", justify="left", wraplength=1000
                  ).pack(anchor="w", pady=(8, 6))

        self.summary = ttk.Label(self, style="Title.TLabel", justify="left")
        self.summary.pack(side="bottom", anchor="w", pady=(8, 0))
        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, background=theme.PANEL, highlightthickness=1, highlightbackground=theme.LINE,
                                width=560, height=300)
        self.log = EventLog(body)
        body.add(self.canvas, weight=4)
        body.add(self.log, weight=1)
        self.canvas.bind("<Configure>", lambda event: self.draw())

    # ------------------------------------------------------------------ to be written by every page

    def new_model(self):
        raise NotImplementedError

    def draw(self):
        """Draw self.model on self.canvas."""
        raise NotImplementedError

    def summary_text(self):
        return ""

    def show_options(self):
        """Enable or disable the page's own buttons after every step."""

    def apply_options(self, **options):
        """Set the page's controls from the options of a demo button (before the model is created)."""

    # ------------------------------------------------------------------ the clock

    def reset(self):
        self._stop_clock()
        self.model = self.new_model()
        self.log.clear()
        self.log.add(self.model.events)
        self.refresh()

    def step(self):
        self._stop_clock()
        self._advance()

    def start_pause(self):
        if self.running:
            self._stop_clock()
        else:
            if self.model.finished or self.model.stalled:
                self.reset()                          # "Restart"
            self.running = True
            self._tick()
        self.refresh()

    def play(self, **options):
        """Used by the demo buttons: set the options, start again from the beginning and run."""
        self.apply_options(**options)
        self.reset()
        self.start_pause()

    def _tick(self):
        self._advance()
        if self.model.finished or self.model.stalled:
            self.running = False
            self.refresh()
        elif self.running:
            self._timer = self.after(self.DELAY_MS, self._tick)

    def _advance(self):
        self.log.add(self.model.step())
        self.refresh()

    def _stop_clock(self):
        self.running = False
        if self._timer is not None:
            self.after_cancel(self._timer)
            self._timer = None

    def stop(self):
        self._stop_clock()
        self.refresh()

    def destroy(self):
        self._stop_clock()
        super().destroy()

    def refresh(self):
        if self.model is None:
            return
        done = self.model.finished or self.model.stalled
        self.clock.configure(text=f"t = {self.model.time}")
        self.start_button.configure(text="Pause" if self.running else ("Restart" if done else "Start"))
        self.step_button.configure(state="disabled" if done else "normal")
        self.summary.configure(text=self.summary_text())
        self.show_options()
        self.draw()

    # ------------------------------------------------------------------ drawing helpers

    def text(self, x, y, text, color=theme.TEXT, font="normal", anchor="w", **options):
        return self.canvas.create_text(x, y, text=text, fill=color, font=theme.FONTS[font], anchor=anchor, **options)

    def box(self, x1, y1, x2, y2, fill=theme.PANEL, outline=theme.LINE, **options):
        return theme.round_rect(self.canvas, x1, y1, x2, y2, radius=8, fill=fill, outline=outline, **options)
