from tkinter import messagebox

import ttkbootstrap as ttk

from services import send_message, list_messages, delete_message
from .config import DATE_FMT


class MessagesTab(ttk.Frame):
    def __init__(self, parent, ctx):
        super().__init__(parent)
        self.ctx = ctx
        self.bodies = {}

        self.tree = ttk.Treeview(self, columns=("time", "author", "body"),
                                 show="headings", selectmode="browse")
        self.tree.heading("time", text="Vreme")
        self.tree.heading("author", text="Autor")
        self.tree.heading("body", text="Poruka")
        self.tree.column("time", width=120)
        self.tree.column("author", width=100)
        self.tree.column("body", width=300)
        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.tree.bind("<Double-1>", self.show)

        row = ttk.Frame(self)
        row.pack(fill="x", padx=6, pady=(0, 6))
        self.entry = ttk.Entry(row)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", self.send)
        ttk.Button(row, text="Posalji", command=self.send).pack(side="left", padx=(6, 0))
        ttk.Button(row, text="Obrisi", command=self.remove).pack(side="left", padx=(6, 0))

    def selected_id(self):
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        self.bodies.clear()
        team_id = self.ctx.get_team_id()
        if team_id is None:
            return
        for message_id, author, body, created_at in list_messages(self.ctx.user_id, team_id):
            self.bodies[message_id] = (author, created_at, body)
            one_line = body.replace("\n", " ")
            self.tree.insert("", "end", iid=str(message_id),
                             values=(created_at.strftime(DATE_FMT), author, one_line))

    def send(self, event=None):
        team_id = self.ctx.get_team_id()
        if team_id is None:
            messagebox.showinfo("CoachTrack", "Prvo izaberi ili napravi tim.")
            return
        try:
            send_message(team_id, self.ctx.user_id, self.entry.get())
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e))
            return
        self.entry.delete(0, "end")
        self.refresh()

    def show(self, event=None):
        message_id = self.selected_id()
        if message_id is None:
            return
        author, created_at, body = self.bodies[message_id]
        messagebox.showinfo(f"{author} – {created_at.strftime(DATE_FMT)}", body)

    def remove(self):
        message_id = self.selected_id()
        if message_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi poruku iz liste.")
            return
        if messagebox.askyesno("CoachTrack", "Obrisati poruku?"):
            delete_message(message_id, self.ctx.user_id)
            self.refresh()