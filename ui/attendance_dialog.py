import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk

from services import get_attendance, save_attendance


def show_attendance_dialog(ctx, training_id, date, title):
    rows = get_attendance(ctx.user_id, training_id)
    if not rows:
        messagebox.showinfo("CoachTrack", "U ovom timu nema igraca.")
        return

    names = {pid: name for pid, name, present in rows}
    state = {pid: (None if present is None else bool(present)) for pid, name, present in rows}

    win = tk.Toplevel(ctx.root)
    win.title(f"Prisustvo: {title} ({date})")
    win.geometry("420x520")
    win.transient(ctx.root)
    win.grab_set()

    ttk.Label(win, text="Klikni na igraca da promenis status.").pack(anchor="w", padx=8, pady=(8, 0))

    tree = ttk.Treeview(win, columns=("name", "status"), show="headings", selectmode="none")
    tree.heading("name", text="Igrac")
    tree.heading("status", text="Status")
    tree.column("name", width=240)
    tree.column("status", width=120, anchor="center")
    tree.pack(fill="both", expand=True, padx=8, pady=8)

    counter = ttk.Label(win)
    counter.pack(anchor="w", padx=8)

    def label(pid):
        return {True: "✔ Dosao", False: "✘ Nije", None: "—"}[state[pid]]

    def update_counter():
        present_count = sum(1 for value in state.values() if value)
        counter.config(text=f"Doslo: {present_count} / {len(state)}")

    def refresh_row(pid):
        tree.item(str(pid), values=(names[pid], label(pid)))
        update_counter()

    def toggle(event):
        row = tree.identify_row(event.y)
        if row:
            pid = int(row)
            state[pid] = not state[pid]   # None -> True, True -> False, False -> True
            refresh_row(pid)

    def all_present():
        for pid in state:
            state[pid] = True
            refresh_row(pid)

    def save():
        present_ids = {pid for pid, value in state.items() if value}
        try:
            save_attendance(ctx.user_id, training_id, present_ids)
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e), parent=win)
            return
        messagebox.showinfo("CoachTrack", "Prisustvo je sacuvano.", parent=win)
        win.destroy()
        ctx.on_stats_changed()

    for pid in state:
        tree.insert("", "end", iid=str(pid), values=(names[pid], label(pid)))
    update_counter()
    tree.bind("<ButtonRelease-1>", toggle)

    buttons = ttk.Frame(win)
    buttons.pack(fill="x", padx=8, pady=8)
    ttk.Button(buttons, text="Svi prisutni", command=all_present).pack(side="left")
    ttk.Button(buttons, text="Sacuvaj", command=save).pack(side="right")