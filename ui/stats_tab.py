import tkinter as tk

import ttkbootstrap as tb
import ttkbootstrap as ttk

from services import goal_totals, attendance_stats
from .trend import trend_of


class StatsTab(ttk.Frame):
    def __init__(self, parent, ctx):
        super().__init__(parent)
        self.ctx = ctx
        self.style = tb.Style()

        # platno sa klizačem, a unutra mreza sa redovima
        self.canvas = tk.Canvas(self, highlightthickness=0, bg=self.style.colors.bg)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.grid_frame = ttk.Frame(self.canvas, padding=10)
        self.window = self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")

        # oblast klizanja prati veličinu sadržaja, a mreža se razvuče do širine prozora
        self.grid_frame.bind(
            "<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind(
            "<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))

        # točkić miša radi samo dok je pokazivač iznad statistike
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._wheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

        for col, (title, minsize, weight) in enumerate([
                ("IGRAČ", 190, 0), ("TRENINZI", 90, 0), ("REDOVNOST", 230, 1),
                ("GOLOVI", 70, 0), ("ASISTENCIJE", 100, 0), ("TREND", 150, 0)]):
            self.grid_frame.grid_columnconfigure(col, minsize=minsize, weight=weight)
            ttk.Label(self.grid_frame, text=title, font=("Segoe UI", 8, "bold"),
                      bootstyle="secondary").grid(row=0, column=col, sticky="w", padx=6, pady=(0, 8))

        self.style.configure("primary.Horizontal.TProgressbar", thickness=8)

    def _wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def _avatar(self, parent, name):
        """Krug sa prvim slovom imena."""
        canvas = tk.Canvas(parent, width=30, height=30, highlightthickness=0,
                           bg=self.style.colors.bg)
        canvas.create_oval(1, 1, 29, 29, fill=self.style.colors.primary, outline="")
        canvas.create_text(15, 15, text=name[:1].upper(), fill="white",
                           font=("Segoe UI", 10, "bold"))
        return canvas

    def refresh(self, progress_rows):
        """progress_rows je rezultat progress_stats, izracunat jednom u aplikaciji."""
        # obriši stare redove (sve osim zaglavlja u redu 0)
        for widget in self.grid_frame.grid_slaves():
            if int(widget.grid_info()["row"]) > 0:
                widget.destroy()

        team_id = self.ctx.get_team_id()
        if team_id is None:
            return

        trends = {}
        for pid, name, pct_recent, pct_prev, c_recent, c_prev in progress_rows:
            trends[pid] = trend_of(pct_recent, pct_prev, c_recent, c_prev)

        totals = goal_totals(self.ctx.user_id, team_id)
        rows = attendance_stats(self.ctx.user_id, team_id)
        rows.sort(key=lambda r: (r[4] is None, -(r[4] or 0), r[1]))

        for i, (player_id, name, total, came, percent) in enumerate(rows, start=1):
            # igrač: krug + ime
            cell = ttk.Frame(self.grid_frame)
            cell.grid(row=i, column=0, sticky="w", padx=6, pady=6)
            self._avatar(cell, name).pack(side="left")
            ttk.Label(cell, text=name, font=("Segoe UI", 11)).pack(side="left", padx=10)

            ttk.Label(self.grid_frame, text=f"{came} / {total}").grid(row=i, column=1, padx=6)

            # redovnost: traka + procenat
            bar_cell = ttk.Frame(self.grid_frame)
            bar_cell.grid(row=i, column=2, sticky="ew", padx=6)
            ttk.Progressbar(bar_cell, value=percent or 0, maximum=100,
                            bootstyle="primary").pack(side="left", fill="x", expand=True)
            ttk.Label(bar_cell, text=f"{percent}%" if percent is not None else "—",
                      width=5, anchor="e").pack(side="left", padx=(8, 0))

            goals, assists = totals.get(player_id, (0, 0))
            ttk.Label(self.grid_frame, text=str(goals)).grid(row=i, column=3, padx=6)
            ttk.Label(self.grid_frame, text=str(assists)).grid(row=i, column=4, padx=6)

            # trend sa bojom
            score, text = trends.get(player_id, (0, "—"))
            color = "success" if score > 0 else "danger" if score < 0 else "secondary"
            ttk.Label(self.grid_frame, text=text, bootstyle=color,
                      font=("Segoe UI", 10, "bold")).grid(row=i, column=5, sticky="w", padx=6)
