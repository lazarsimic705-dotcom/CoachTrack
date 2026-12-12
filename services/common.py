import os
from contextlib import contextmanager

from Database import get_connection

PHOTOS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "slike"
)
os.makedirs(PHOTOS_DIR, exist_ok=True)

ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".gif"}


class AccessDenied(ValueError):
    """Korisnik nije vlasnik trazenog resursa (ili resurs ne postoji)."""


@contextmanager
def db():
    """Otvara konekciju, commit-uje na kraju, rollback na gresku, uvek zatvara."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def require_team(cursor, user_id, team_id):
    cursor.execute(
        "SELECT 1 FROM teams WHERE id = %s AND owner_id = %s", (team_id, user_id)
    )
    if cursor.fetchone() is None:
        raise AccessDenied("Tim nije pronadjen.")


def team_of_player(cursor, user_id, player_id):
    cursor.execute(
        "SELECT p.team_id FROM players p JOIN teams t ON t.id = p.team_id "
        "WHERE p.id = %s AND t.owner_id = %s",
        (player_id, user_id),
    )
    row = cursor.fetchone()
    if row is None:
        raise AccessDenied("Igrac nije pronadjen.")
    return row[0]


def team_of_training(cursor, user_id, training_id):
    cursor.execute(
        "SELECT tr.team_id FROM trainings tr JOIN teams t ON t.id = tr.team_id "
        "WHERE tr.id = %s AND t.owner_id = %s",
        (training_id, user_id),
    )
    row = cursor.fetchone()
    if row is None:
        raise AccessDenied("Trening nije pronadjen.")
    return row[0]


def remove_photo_file(file_name):
    if not file_name:
        return
    path = os.path.join(PHOTOS_DIR, file_name)
    if os.path.isfile(path):
        os.remove(path)