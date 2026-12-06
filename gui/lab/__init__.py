"""The Concurrency lab tab: one page for each topic."""

from tkinter import ttk

from gui.lab.deadlock_page import DeadlockPage
from gui.lab.faults_page import FaultsPage
from gui.lab.race_page import RacePage
from gui.lab.threads_page import ThreadsPage


class LabTab(ttk.Frame):
    PAGES = [("threads", "Concurrency & threads", ThreadsPage), ("race", "Race condition", RacePage),
             ("deadlock", "Deadlock", DeadlockPage), ("faults", "Fault containment", FaultsPage)]

    def __init__(self, parent):
        super().__init__(parent, padding=(0, 6, 0, 0))
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        self.pages = {}
        for key, title, page_class in self.PAGES:
            self.pages[key] = page_class(self.notebook)
            self.notebook.add(self.pages[key], text=title)

    def current(self):
        """The page that is on the screen."""
        return self.nametowidget(self.notebook.select())

    def show(self, key, **options):
        """Open a page and run the demo with these options."""
        for page in self.pages.values():
            page.stop()
        self.notebook.select(self.pages[key])
        self.pages[key].play(**options)
