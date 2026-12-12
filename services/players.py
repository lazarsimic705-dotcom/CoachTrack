import os
import shutil
import uuid

from .common import (
    ALLOWED_EXT, PHOTOS_DIR, db, require_team, team_of_player, remove_photo_file,
)
from .stats import invalidate_progress
from .teams import PLAN_LIMITS


def list_players(user_id, team_id):
    with db() as cursor:
        require_team(cursor, user_id, team_id)
        cursor.execute(
            "SELECT id, name, position, note FROM players WHERE team_id = %s ORDER BY name",
            (team_id,),
        )
        return cursor.fetchall()


def add_player(user_id, team_id, name, position="", note=""):
    name = name.strip()
    if not name:
        raise ValueError("Unesi ime igraca.")

    with db() as cursor:
        require_team(cursor, user_id, team_id)
        cursor.execute(
            "SELECT u.plan FROM teams t JOIN users u ON u.id = t.owner_id WHERE t.id = %s",
            (team_id,),
        )
        row = cursor.fetchone()
        plan = row[0] if row and row[0] in PLAN_LIMITS else "free"
        limit = PLAN_LIMITS[plan]["players"]

        if limit is not None:
            cursor.execute("SELECT COUNT(*) FROM players WHERE team_id = %s", (team_id,))
            if cursor.fetchone()[0] >= limit:
                raise ValueError(f"FREE plan dozvoljava do {limit} igraca po timu. Predji na PRO.")

        cursor.execute(
            "INSERT INTO players (team_id, name, position, note) VALUES (%s, %s, %s, %s)",
            (team_id, name, position.strip() or None, note.strip() or None),
        )
    invalidate_progress(team_id)


def update_player(user_id, player_id, name, position="", note=""):
    name = name.strip()
    if not name:
        raise ValueError("Unesi ime igraca.")
    with db() as cursor:
        team_id = team_of_player(cursor, user_id, player_id)
        cursor.execute(
            "UPDATE players SET name = %s, position = %s, note = %s WHERE id = %s",
            (name, position.strip() or None, note.strip() or None, player_id),
        )
    invalidate_progress(team_id)


def delete_player(user_id, player_id):
    with db() as cursor:
        team_id = team_of_player(cursor, user_id, player_id)
        cursor.execute("SELECT photo_file FROM players WHERE id = %s", (player_id,))
        row = cursor.fetchone()
        photo = row[0] if row else None
        cursor.execute("DELETE FROM attendance WHERE player_id = %s", (player_id,))
        cursor.execute("DELETE FROM match_stats WHERE player_id = %s", (player_id,))
        cursor.execute("DELETE FROM players WHERE id = %s", (player_id,))
    remove_photo_file(photo)
    invalidate_progress(team_id)


def get_player_photo(user_id, player_id):
    with db() as cursor:
        team_of_player(cursor, user_id, player_id)
        cursor.execute("SELECT photo_file FROM players WHERE id = %s", (player_id,))
        row = cursor.fetchone()
    return row[0] if row else None


def set_player_photo(user_id, player_id, source_path):
    ext = os.path.splitext(source_path)[1].lower()
    if ext not in ALLOWED_EXT:
        raise ValueError("Dozvoljene su samo slike: png, jpg, jpeg, gif.")
    if not os.path.isfile(source_path):
        raise ValueError("Fajl ne postoji.")

    with db() as cursor:
        team_of_player(cursor, user_id, player_id)  # provera pre kopiranja fajla
        cursor.execute("SELECT photo_file FROM players WHERE id = %s", (player_id,))
        row = cursor.fetchone()
        old_file = row[0] if row else None

        file_name = f"{uuid.uuid4().hex}{ext}"
        dest = os.path.join(PHOTOS_DIR, file_name)
        shutil.copy2(source_path, dest)
        try:
            cursor.execute(
                "UPDATE players SET photo_file = %s WHERE id = %s", (file_name, player_id)
            )
        except Exception:
            remove_photo_file(file_name)
            raise
    remove_photo_file(old_file)