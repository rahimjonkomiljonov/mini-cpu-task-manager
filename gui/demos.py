"""The Demos tab: one button for every behaviour, grouped by concept.

A button creates the processes, chooses the policy and the settings, and lets the simulation run
(scheduling demos), or opens the right page of the Concurrency lab (the other demos).
The buttons come from core/scenarios.py: add a demo there and it appears here.
The list scrolls when the window is too small to show every group.
"""

import tkinter as tk
from tkinter import ttk

from core import scenarios
from gui import theme


class DemosTab(ttk.Frame):
    COLUMNS = 2

    def __init__(self, parent, on_demo):
        super().__init__(parent, padding=(14, 10, 4, 4))
        ttk.Label(self, text="Press a button: the processes are created and the demo runs by itself. "
                             "Press Pause to stop it, Step to go one tick at a time.",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 4))

        self.canvas = tk.Canvas(self, background=theme.BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        grid = ttk.Frame(self.canvas)
        window = self.canvas.create_window(0, 0, window=grid, anchor="nw")
        grid.bind("<Configure>", lambda event: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(window, width=event.width))
        self.bind_all("<MouseWheel>", self._scroll)          # the wheel scrolls the list (see _scroll)

        for column in range(self.COLUMNS):
            grid.columnconfigure(column, weight=1, uniform="demo")
        self.buttons = {}
        for i, (title, text, demos) in enumerate(scenarios.GROUPS):
            row, column = divmod(i, self.COLUMNS)
            group = ttk.LabelFrame(grid, text=title, padding=(10, 2, 10, 6))
            group.grid(row=row, column=column, sticky="nsew", padx=5, pady=3)
            ttk.Label(group, text=text, style="Muted.TLabel", justify="left", wraplength=470
                      ).pack(anchor="w", pady=(0, 4))
            buttons = ttk.Frame(group)
            buttons.pack(anchor="w")
            per_row = 2 if len(demos) > 3 else len(demos)        # four buttons do not fit in one row
            for n, demo in enumerate(demos):
                button = ttk.Button(buttons, text=demo.button, style="Demo.TButton", command=lambda d=demo: on_demo(d))
                button.grid(row=n // per_row, column=n % per_row, sticky="w", padx=(0, 6), pady=(0, 3))
                self.buttons[demo.key] = button

    def _scroll(self, event):
        """Scroll one step per wheel event, but only when the mouse is over this tab (other tabs keep their wheel)."""
        if str(event.widget).startswith(str(self)):
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
