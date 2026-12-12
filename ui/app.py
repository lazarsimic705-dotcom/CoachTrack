import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog

import ttkbootstrap as tb
import ttkbootstrap as ttk

from services import list_teams, create_team, delete_team, get_user_plan, \
    upcoming_trainings, progress_stats
from .config import PROGRESS_WINDOW
from .context import Context
from .players_tab import PlayersTab
from .trainings_tab import TrainingsTab
from .photos_tab import PhotosTab
from .stats_tab import StatsTab
from .progress_tab import ProgressTab
from .messages_tab import MessagesTab


class App:
    def __init__(self, user_id, user_name):
        self.user_id = user_id
        self.plan = get_user_plan(user_id)
        self.is_pro = (self.plan == "pro")
        self.teams = []
        # Statistika i Napredak se racunaju samo kad su otvoreni i kad su se podaci promenili
        self.stats_dirty = True

        self.root = tb.Window(themename="cosmo")
        style = tb.Style()
        style.configure("Treeview", rowheight=34, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), padding=8)
        style.configure("TNotebook.Tab", padding=(18, 9), font=("Segoe UI", 10))
        self.root.title(f"CoachTrack – {user_name} ({self.plan.upper()})")
        self.root.geometry("900x520")

        self.ctx = Context(self.root, user_id, self.current_team_id, self.mark_stats_dirty)

        self._build_team_panel()
        self._build_tabs()

    # ---------- izgled ----------

    def _build_team_panel(self):
        left = ttk.LabelFrame(self.root, text="Timovi")
        left.pack(side="left", fill="y", padx=10, pady=10)

        self.team_list = tk.Listbox(
            left, width=22, exportselection=False, font=("Segoe UI", 11),
            borderwidth=0, highlightthickness=0, activestyle="none",
            selectbackground="#e3edff", selectforeground="#1f2933", background="white")
        self.team_list.pack(padx=6, pady=6, fill="y", expand=True)
        self.team_list.bind("<<ListboxSelect>>", lambda event: self.refresh_team_data())
        ttk.Button(left, text="Novi tim", command=self.new_team,
                   bootstyle="primary").pack(fill="x", padx=6, pady=2)
        ttk.Button(left, text="Obriši tim", command=self.remove_team,
                   bootstyle="secondary-outline").pack(fill="x", padx=6, pady=(2, 6))

    def _build_tabs(self):
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)

        self.players_tab = PlayersTab(self.tabs, self.ctx)
        self.trainings_tab = TrainingsTab(self.tabs, self.ctx)
        self.photos_tab = PhotosTab(self.tabs, self.ctx)
        self.stats_tab = StatsTab(self.tabs, self.ctx)
        self.progress_tab = ProgressTab(self.tabs, self.ctx)
        self.messages_tab = MessagesTab(self.tabs, self.ctx)

        self.tabs.add(self.players_tab, text="Igrači")
        self.tabs.add(self.trainings_tab, text="Treninzi")
        self.tabs.add(self.photos_tab, text="Slike")
        self.tabs.add(self.stats_tab, text="Statistika")
        self.tabs.add(self.progress_tab, text="Napredak")
        self.tabs.add(self.messages_tab, text="Poruke")

        # FREE plan: PRO tabovi su zaključani
        if not self.is_pro:
            for tab, name in ((self.photos_tab, "Slike"), (self.stats_tab, "Statistika"),
                              (self.progress_tab, "Napredak")):
                self.tabs.tab(tab, text=f"{name} (PRO)", state="disabled")

        # povezujemo tek kad su svi tabovi napravljeni
        self.tabs.bind("<<NotebookTabChanged>>", lambda event: self.refresh_visible_stats())

    # ---------- osvezavanje ----------

    def current_team_id(self):
        selection = self.team_list.curselection()
        return self.teams[selection[0]][0] if selection else None

    def refresh_visible_stats(self):
        """Osvezava Statistiku i Napredak samo ako su podaci stari i jedan od tih tabova je otvoren.
        progress_stats se poziva jednom i rezultat koriste oba taba."""
        if not self.stats_dirty:
            return
        if self.tabs.select() not in (str(self.stats_tab), str(self.progress_tab)):
            return
        team_id = self.current_team_id()
        rows = progress_stats(self.user_id, team_id, PROGRESS_WINDOW) if team_id is not None else []
        self.stats_tab.refresh(rows)
        self.progress_tab.refresh(rows)
        self.stats_dirty = False

    def mark_stats_dirty(self):
        """Poziva se posle svake izmene koja utice na statistiku."""
        self.stats_dirty = True
        self.refresh_visible_stats()

    def refresh_team_data(self):
        self.players_tab.refresh()
        self.trainings_tab.refresh()
        self.photos_tab.refresh()
        self.messages_tab.refresh()
        self.mark_stats_dirty()

    # ---------- timovi ----------

    def refresh_teams(self):
        self.teams = list_teams(self.user_id)
        self.team_list.delete(0, "end")
        for team_id, name in self.teams:
            self.team_list.insert("end", name)
        if self.teams:
            self.team_list.selection_set(0)
        self.refresh_team_data()

    def new_team(self):
        name = simpledialog.askstring("Novi tim", "Naziv tima:")
        if name is None:
            return
        try:
            create_team(self.user_id, name)
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e))
            return
        self.refresh_teams()

    def remove_team(self):
        team_id = self.current_team_id()
        if team_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi tim iz liste.")
            return
        if messagebox.askyesno("CoachTrack", "Obrisati tim sa svim igracima i treninzima?"):
            try:
                delete_team(self.user_id, team_id)
            except ValueError as e:
                messagebox.showwarning("CoachTrack", str(e))
                return
            self.refresh_teams()

    # ---------- podsetnici i pokretanje ----------

    def show_reminders(self):
        if not self.is_pro:
            return  # podsetnici su samo za PRO plan
        upcoming = upcoming_trainings(self.user_id, 24)
        if not upcoming:
            return

        today = datetime.now().date()
        lines = []
        for starts_at, title, team_name, event_type in upcoming:
            day = "Danas" if starts_at.date() == today else "Sutra"
            label = "Utakmica" if event_type == "utakmica" else "Trening"
            lines.append(f"• {day} {starts_at.strftime('%H:%M')} – {label}: {title} ({team_name})")

        messagebox.showinfo("Podsetnik", "Događaji u narednih 24 sata:\n\n" + "\n".join(lines))

    def run(self):
        self.refresh_teams()
        self.root.after(500, self.show_reminders)
        self.root.mainloop()
