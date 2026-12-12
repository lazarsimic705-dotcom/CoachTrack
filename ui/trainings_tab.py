from datetime import datetime, timedelta
from tkinter import messagebox, simpledialog

import ttkbootstrap as ttk

from services import list_trainings, create_training, delete_training
from .config import DATE_FMT
from .attendance_dialog import show_attendance_dialog
from .match_stats_dialog import show_match_stats_dialog


class TrainingsTab(ttk.Frame):
    def __init__(self, parent, ctx):
        super().__init__(parent)
        self.ctx = ctx

        self.tree = ttk.Treeview(self, columns=("date", "title", "type", "duration", "plan"),
                                 show="headings", selectmode="browse")
        self.tree.heading("date", text="Datum i vreme")
        self.tree.heading("title", text="Naziv")
        self.tree.heading("type", text="Vrsta")
        self.tree.heading("duration", text="Min")
        self.tree.heading("plan", text="Plan vezbi")
        self.tree.column("date", width=125)
        self.tree.column("title", width=130)
        self.tree.column("type", width=75)
        self.tree.column("duration", width=45)
        self.tree.column("plan", width=200)
        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.tree.bind("<Double-1>", lambda event: self.open_attendance())

        buttons = ttk.Frame(self)
        buttons.pack(pady=(0, 6))
        ttk.Button(buttons, text="Novi trening", command=self.new).pack(side="left", padx=3)
        ttk.Button(buttons, text="Prisustvo", command=self.open_attendance).pack(side="left", padx=3)
        ttk.Button(buttons, text="Obrisi", command=self.remove).pack(side="left", padx=3)
        ttk.Button(buttons, text="Golovi / asistencije", command=self.open_match_stats).pack(side="left", padx=3)

    def selected_id(self):
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        team_id = self.ctx.get_team_id()
        if team_id is None:
            return
        for training_id, title, starts_at, duration, plan, event_type in list_trainings(
                self.ctx.user_id, team_id):
            self.tree.insert("", "end", iid=str(training_id),
                             values=(starts_at.strftime(DATE_FMT), title,
                                     event_type.capitalize(), duration, plan or ""))

    def new(self):
        team_id = self.ctx.get_team_id()
        if team_id is None:
            messagebox.showinfo("CoachTrack", "Prvo izaberi ili napravi tim.")
            return
        title = simpledialog.askstring("Novi trening", "Naziv:", initialvalue="Trening")
        if title is None:
            return

        is_match = messagebox.askyesno("Novi dogadjaj", "Da li je ovo utakmica?\n\n(Ne = obican trening)")
        event_type = "utakmica" if is_match else "trening"

        tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=18, minute=0)
        date_text = simpledialog.askstring(
            "Novi trening", "Datum i vreme (GGGG-MM-DD ČČ:MM):",
            initialvalue=tomorrow.strftime(DATE_FMT))
        if date_text is None:
            return
        try:
            starts_at = datetime.strptime(date_text.strip(), DATE_FMT)
        except ValueError:
            messagebox.showwarning("CoachTrack", "Datum mora biti u obliku 2026-10-27 18:00")
            return
        duration = simpledialog.askinteger("Novi trening", "Trajanje (min):", initialvalue=90)
        if duration is None:
            return

        plan = ""
        if not is_match:  # plan vežbi se pita samo za trening
            plan = simpledialog.askstring("Novi trening", "Plan vežbi:") or ""
        try:
            create_training(self.ctx.user_id, team_id, title, starts_at, duration, plan, event_type)
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e))
            return
        self.refresh()
        self.ctx.on_stats_changed()

    def remove(self):
        training_id = self.selected_id()
        if training_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi trening iz liste.")
            return
        if messagebox.askyesno("CoachTrack", "Obrisati trening?"):
            try:
                delete_training(self.ctx.user_id, training_id)
            except ValueError as e:
                messagebox.showwarning("CoachTrack", str(e))
                return
            self.refresh()
            self.ctx.on_stats_changed()

    def open_attendance(self):
        training_id = self.selected_id()
        if training_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi trening iz liste.")
            return
        date, title = self.tree.item(str(training_id), "values")[:2]
        show_attendance_dialog(self.ctx, training_id, date, title)

    def open_match_stats(self):
        training_id = self.selected_id()
        if training_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi trening ili utakmicu iz liste.")
            return
        date, title = self.tree.item(str(training_id), "values")[:2]
        show_match_stats_dialog(self.ctx, training_id, date, title)
