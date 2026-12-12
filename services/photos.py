import os
import shutil
import uuid

from .common import (
    ALLOWED_EXT, PHOTOS_DIR, AccessDenied, db, require_team, remove_photo_file,
)


def add_photo(user_id, team_id, source_path, caption=""):
    """Kopira sliku u folder 'slike' i upisuje je u bazu."""
    ext = os.path.splitext(source_path)[1].lower()
    if ext not in ALLOWED_EXT:
        raise ValueError("Dozvoljene su samo slike: png, jpg, jpeg, gif.")
    if not os.path.isfile(source_path):
        raise ValueError("Fajl ne postoji.")

    with db() as cursor:
        require_team(cursor, user_id, team_id)  # provera pre kopiranja fajla

        file_name = f"{uuid.uuid4().hex}{ext}"
        dest = os.path.join(PHOTOS_DIR, file_name)
        shutil.copy2(source_path, dest)
        try:
            cursor.execute(
                "INSERT INTO photos (team_id, file_name, caption) VALUES (%s, %s, %s)",
                (team_id, file_name, caption.strip() or None),
            )
        except Exception:
            remove_photo_file(file_name)
            raise


def list_photos(user_id, team_id):
    with db() as cursor:
        require_team(cursor, user_id, team_id)
        cursor.execute(
            "SELECT id, file_name, caption, created_at FROM photos "
            "WHERE team_id = %s ORDER BY created_at DESC, id DESC",
            (team_id,),
        )
        return cursor.fetchall()


def delete_photo(user_id, photo_id):
    with db() as cursor:
        cursor.execute(
            "SELECT ph.file_name FROM photos ph JOIN teams t ON t.id = ph.team_id "
            "WHERE ph.id = %s AND t.owner_id = %s",
            (photo_id, user_id),
        )
        row = cursor.fetchone()
        if row is None:
            raise AccessDenied("Slika nije pronadjena.")
        file_name = row[0]
        cursor.execute("DELETE FROM photos WHERE id = %s", (photo_id,))
    remove_photo_file(file_name)
