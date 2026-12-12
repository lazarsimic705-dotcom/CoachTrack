import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk

from services import get_match_stats, save_match_stats


def show_match_stats_dialog(ctx, training_id, date, title):
    rows = get_match_stats(ctx.user_id, training_id)
    if not rows:
        messagebox.showinfo("CoachTrack", "U ovom timu nema igrača.")
        return

    names = {pid: name for pid, name, goals, assists in rows}
    stats = {pid: [goals, assists] for pid, name, goals, assists in rows}   # [golovi, asistencije]

    win = tk.Toplevel(ctx.root)
    win.title(f"Golovi i asistencije: {title} ({date})")
    win.geometry("460x480")
    win.transient(ctx.root)
    win.grab_set()

    ttk.Label(win, text="Izaberi igraca, pa klikni dugme.").pack(anchor="w", padx=8, pady=(8, 0))

    tree = ttk.Treeview(win, columns=("name", "goals", "assists"),
                        show="headings", selectmode="browse")
    tree.heading("name", text="Igrac")
    tree.heading("goals", text="Golovi")
    tree.heading("assists", text="Asistencije")
    tree.column("name", width=200)
    tree.column("goals", width=90, anchor="center")
    tree.column("assists", width=100, anchor="center")
    tree.pack(fill="both", expand=True, padx=8, pady=8)

    total_label = ttk.Label(win)
    total_label.pack(anchor="w", padx=8)

    def update_total():
        goals = sum(v[0] for v in stats.values())
        assists = sum(v[1] for v in stats.values())
        total_label.config(text=f"Ukupno: {goals} golova, {assists} asistencija")

    def refresh_row(pid):
        tree.item(str(pid), values=(names[pid], stats[pid][0], stats[pid][1]))
        update_total()

    def change(index, delta):
        selection = tree.selection()
        if not selection:
            messagebox.showinfo("CoachTrack", "Izaberi igraca iz liste.", parent=win)
            return
        pid = int(selection[0])
        stats[pid][index] = max(0, stats[pid][index] + delta)
        refresh_row(pid)

    def save():
        values = {pid: (goals, assists) for pid, (goals, assists) in stats.items()}
        try:
            save_match_stats(ctx.user_id, training_id, values)
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e), parent=win)
            return
        messagebox.showinfo("CoachTrack", "Sacuvano.", parent=win)
        win.destroy()
        ctx.on_stats_changed()

    for pid in stats:
        tree.insert("", "end", iid=str(pid), values=(names[pid], stats[pid][0], stats[pid][1]))
    update_total()

    buttons = ttk.Frame(win)
    buttons.pack(fill="x", padx=8, pady=(8, 2))
    ttk.Button(buttons, text="+ Gol", command=lambda: change(0, 1)).pack(side="left", padx=2)
    ttk.Button(buttons, text="– Gol", command=lambda: change(0, -1)).pack(side="left", padx=2)
    ttk.Button(buttons, text="+ Asistencija", command=lambda: change(1, 1)).pack(side="left", padx=2)
    ttk.Button(buttons, text="– Asistencija", command=lambda: change(1, -1)).pack(side="left", padx=2)
    ttk.Button(win, text="Sacuvaj", command=save).pack(pady=8)