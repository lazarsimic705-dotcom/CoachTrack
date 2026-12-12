import os
from tkinter import messagebox, simpledialog, filedialog

import ttkbootstrap as ttk
from PIL import Image, ImageTk, ImageOps

from services import (
    PHOTOS_DIR, list_players, add_player, update_player, delete_player,
    get_player_photo, set_player_photo,
)


class PlayersTab(ttk.Frame):
    def __init__(self, parent, ctx):
        super().__init__(parent)
        self.ctx = ctx
        self._image = None   # mora ostati sacuvana, inace slika nestane

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(body, columns=("name", "position", "note"),
                                 show="headings", selectmode="browse")
        self.tree.heading("name", text="Ime")
        self.tree.heading("position", text="Pozicija")
        self.tree.heading("note", text="Beleška (privatna)")
        self.tree.column("name", width=130)
        self.tree.column("position", width=90)
        self.tree.column("note", width=170)
        self.tree.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        self.tree.bind("<<TreeviewSelect>>", self.show_preview)

        self.preview = ttk.Label(body, text="Izaberi igraca", anchor="center", width=28)
        self.preview.pack(side="right", padx=6, pady=6)

        buttons = ttk.Frame(self)
        buttons.pack(pady=(0, 6))
        ttk.Button(buttons, text="Dodaj igraca", command=self.new).pack(side="left", padx=3)
        ttk.Button(buttons, text="Izmeni", command=self.edit).pack(side="left", padx=3)
        ttk.Button(buttons, text="Slika igraca", command=self.choose_photo).pack(side="left", padx=3)
        ttk.Button(buttons, text="Obrisi", command=self.remove).pack(side="left", padx=3)

    def selected_id(self):
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        team_id = self.ctx.get_team_id()
        if team_id is not None:
            for player_id, name, position, note in list_players(self.ctx.user_id, team_id):
                self.tree.insert("", "end", iid=str(player_id),
                                 values=(name, position or "", note or ""))
        self.show_preview()

    def show_preview(self, event=None):
        player_id = self.selected_id()
        if player_id is None:
            self._image = None
            self.preview.config(image="", text="Izaberi igraca")
            return
        file_name = get_player_photo(self.ctx.user_id, player_id)
        if not file_name:
            self._image = None
            self.preview.config(image="", text="Nema slike")
            return
        try:
            img = ImageOps.exif_transpose(Image.open(os.path.join(PHOTOS_DIR, file_name)))
            img.thumbnail((200, 200))
            self._image = ImageTk.PhotoImage(img)
            self.preview.config(image=self._image, text="")
        except OSError:
            self._image = None
            self.preview.config(image="", text="Slika se ne moze otvoriti.")

    def choose_photo(self):
        player_id = self.selected_id()
        if player_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi igraca iz liste.")
            return
        path = filedialog.askopenfilename(
            title="Izaberi sliku igraca",
            filetypes=[("Slike", "*.png *.jpg *.jpeg *.gif")])
        if not path:
            return
        try:
            set_player_photo(self.ctx.user_id, player_id, path)
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e))
            return
        self.show_preview()

    def new(self):
        team_id = self.ctx.get_team_id()
        if team_id is None:
            messagebox.showinfo("CoachTrack", "Prvo izaberi ili napravi tim.")
            return
        name = simpledialog.askstring("Novi igrac", "Ime:")
        if name is None:
            return
        position = simpledialog.askstring("Novi igrac", "Pozicija:") or ""
        note = simpledialog.askstring("Novi igrac", "Beleska (privatna):") or ""
        try:
            add_player(self.ctx.user_id, team_id, name, position, note)
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e))
            return
        self.refresh()
        self.ctx.on_stats_changed()

    def edit(self):
        player_id = self.selected_id()
        if player_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi igraca iz liste.")
            return
        old_name, old_position, old_note = self.tree.item(str(player_id), "values")
        name = simpledialog.askstring("Izmena", "Ime:", initialvalue=old_name)
        if name is None:
            return
        position = simpledialog.askstring("Izmena", "Pozicija:", initialvalue=old_position) or ""
        note = simpledialog.askstring("Izmena", "Beleska:", initialvalue=old_note) or ""
        try:
            update_player(self.ctx.user_id, player_id, name, position, note)
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e))
            return
        self.refresh()
        self.ctx.on_stats_changed()

    def remove(self):
        player_id = self.selected_id()
        if player_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi igraca iz liste.")
            return
        if messagebox.askyesno("CoachTrack", "Obrisati igraca?"):
            try:
                delete_player(self.ctx.user_id, player_id)
            except ValueError as e:
                messagebox.showwarning("CoachTrack", str(e))
                return
            self.refresh()
            self.ctx.on_stats_changed()