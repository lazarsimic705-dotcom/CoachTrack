import ttkbootstrap as ttk

from .config import PROGRESS_WINDOW
from .trend import trend_of


class ProgressTab(ttk.Frame):
    def __init__(self, parent, ctx):
        super().__init__(parent)
        self.ctx = ctx

        self.tree = ttk.Treeview(
            self, columns=("name", "recent", "previous", "c_recent", "c_previous", "trend"),
            show="headings", selectmode="browse")
        self.tree.heading("name", text="Igrac")
        self.tree.heading("recent", text="Redovnost skoro")
        self.tree.heading("previous", text="Ranije")
        self.tree.heading("c_recent", text="G+A skoro")
        self.tree.heading("c_previous", text="G+A ranije")
        self.tree.heading("trend", text="Trend")
        self.tree.column("name", width=120)
        self.tree.column("recent", width=100, anchor="center")
        self.tree.column("previous", width=70, anchor="center")
        self.tree.column("c_recent", width=80, anchor="center")
        self.tree.column("c_previous", width=80, anchor="center")
        self.tree.column("trend", width=160)
        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.tree.tag_configure("up", foreground="#16a34a")
        self.tree.tag_configure("down", foreground="#dc2626")
        self.tree.tag_configure("same", foreground="#6b7785")

        ttk.Label(
            self,
            text=f"Poredi poslednjih {PROGRESS_WINDOW} dogadjaja sa {PROGRESS_WINDOW} pre njih. "
                 f"G+A = golovi + asistencije.").pack(pady=(0, 6))

    def refresh(self, progress_rows):
        """progress_rows je rezultat progress_stats, izracunat jednom u aplikaciji."""
        self.tree.delete(*self.tree.get_children())
        rows = []
        for player_id, name, pct_recent, pct_prev, c_recent, c_prev in progress_rows:
            score, text = trend_of(pct_recent, pct_prev, c_recent, c_prev)
            rows.append((score, name, player_id, pct_recent, pct_prev, c_recent, c_prev, text))
        rows.sort(key=lambda r: (-r[0], r[1]))        # najbolji prvi
        for score, name, player_id, pct_recent, pct_prev, c_recent, c_prev, text in rows:
            recent_text = f"{pct_recent}%" if pct_recent is not None else "—"
            prev_text = f"{pct_prev}%" if pct_prev is not None else "—"
            tag = "up" if score > 0 else "down" if score < 0 else "same"
            self.tree.insert("", "end", iid=str(player_id),
                             values=(name, recent_text, prev_text, c_recent, c_prev, text),
                             tags=(tag,))