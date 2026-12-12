import os
from tkinter import messagebox, simpledialog, filedialog

import ttkbootstrap as ttk
from PIL import Image, ImageTk, ImageOps

from services import PHOTOS_DIR, list_photos, add_photo, delete_photo
from .config import DATE_FMT


class PhotosTab(ttk.Frame):
    def __init__(self, parent, ctx):
        super().__init__(parent)
        self.ctx = ctx
        self.files = {}      # id slike -> ime fajla
        self._image = None   # mora da ostane sačuvana, inače slika nestane

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(body, columns=("caption", "date"),
                                 show="headings", selectmode="browse")
        self.tree.heading("caption", text="Opis")
        self.tree.heading("date", text="Dodato")
        self.tree.column("caption", width=180)
        self.tree.column("date", width=120)
        self.tree.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        self.tree.bind("<<TreeviewSelect>>", self.show_preview)

        self.preview = ttk.Label(body, text="Izaberi sliku", anchor="center", width=42)
        self.preview.pack(side="right", padx=6, pady=6)

        buttons = ttk.Frame(self)
        buttons.pack(pady=(0, 6))
        ttk.Button(buttons, text="Dodaj sliku", command=self.new).pack(side="left", padx=3)
        ttk.Button(buttons, text="Obrisi", command=self.remove).pack(side="left", padx=3)

    def selected_id(self):
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        self.files.clear()
        team_id = self.ctx.get_team_id()
        if team_id is not None:
            for photo_id, file_name, caption, created_at in list_photos(self.ctx.user_id, team_id):
                self.files[photo_id] = file_name
                self.tree.insert("", "end", iid=str(photo_id),
                                 values=(caption or "", created_at.strftime(DATE_FMT)))
        self.show_preview()

    def show_preview(self, event=None):
        photo_id = self.selected_id()
        if photo_id is None:
            self._image = None
            self.preview.config(image="", text="Izaberi sliku")
            return
        path = os.path.join(PHOTOS_DIR, self.files[photo_id])
        try:
            img = ImageOps.exif_transpose(Image.open(path))   # ispravlja slike sa telefona
            img.thumbnail((320, 320))                         # smanji, ali zadrži proporcije
            self._image = ImageTk.PhotoImage(img)
            self.preview.config(image=self._image, text="")
        except OSError:
            self._image = None
            self.preview.config(image="", text="Slika se ne može otvoriti.")

    def new(self):
        team_id = self.ctx.get_team_id()
        if team_id is None:
            messagebox.showinfo("CoachTrack", "Prvo izaberi ili napravi tim.")
            return
        path = filedialog.askopenfilename(
            title="Izaberi sliku",
            filetypes=[("Slike", "*.png *.jpg *.jpeg *.gif")])
        if not path:
            return
        caption = simpledialog.askstring("Slika", "Opis slike:") or ""
        try:
            add_photo(self.ctx.user_id, team_id, path, caption)
        except ValueError as e:
            messagebox.showwarning("CoachTrack", str(e))
            return
        self.refresh()

    def remove(self):
        photo_id = self.selected_id()
        if photo_id is None:
            messagebox.showinfo("CoachTrack", "Izaberi sliku iz liste.")
            return
        if messagebox.askyesno("CoachTrack", "Obrisati sliku?"):
            try:
                delete_photo(self.ctx.user_id, photo_id)
            except ValueError as e:
                messagebox.showwarning("CoachTrack", str(e))
                return
            self.refresh()
