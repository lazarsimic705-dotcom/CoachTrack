from .common import db, require_team, remove_photo_file
from .stats import invalidate_progress

PLAN_LIMITS = {
    "free": {"teams": 1, "players": 2},
    "pro": {"teams": None, "players": None},
}


def get_user_plan(user_id):
    with db() as cursor:
        cursor.execute("SELECT plan FROM users WHERE id = %s", (user_id,))
        row = cursor.fetchone()
    return row[0] if row and row[0] in PLAN_LIMITS else "free"


def list_teams(user_id):
    with db() as cursor:
        cursor.execute(
            "SELECT id, name FROM teams WHERE owner_id = %s ORDER BY name", (user_id,)
        )
        return cursor.fetchall()


def create_team(user_id, name):
    name = name.strip()
    if not name:
        raise ValueError("Unesi naziv tima.")
    limit = PLAN_LIMITS[get_user_plan(user_id)]["teams"]

    with db() as cursor:
        if limit is not None:
            cursor.execute("SELECT COUNT(*) FROM teams WHERE owner_id = %s", (user_id,))
            if cursor.fetchone()[0] >= limit:
                raise ValueError(f"FREE plan dozvoljava {limit} tim. Predji na PRO za vise timova.")
        cursor.execute(
            "INSERT INTO teams (name, owner_id) VALUES (%s, %s)", (name, user_id)
        )
        return cursor.lastrowid


def delete_team(user_id, team_id):
    """Brise tim i SVE povezane podatke (bazu + fajlove slika)."""
    files = []
    with db() as cursor:
        require_team(cursor, user_id, team_id)

        # skupi fajlove pre brisanja redova
        cursor.execute("SELECT file_name FROM photos WHERE team_id = %s", (team_id,))
        files += [r[0] for r in cursor.fetchall()]
        cursor.execute(
            "SELECT photo_file FROM players WHERE team_id = %s AND photo_file IS NOT NULL",
            (team_id,),
        )
        files += [r[0] for r in cursor.fetchall()]

        # redosled: prvo zavisne tabele, na kraju tim
        cursor.execute(
            "DELETE a FROM attendance a JOIN trainings t ON t.id = a.training_id "
            "WHERE t.team_id = %s", (team_id,),
        )
        cursor.execute(
            "DELETE m FROM match_stats m JOIN trainings t ON t.id = m.training_id "
            "WHERE t.team_id = %s", (team_id,),
        )
        cursor.execute("DELETE FROM messages WHERE team_id = %s", (team_id,))
        cursor.execute("DELETE FROM photos WHERE team_id = %s", (team_id,))
        cursor.execute("DELETE FROM trainings WHERE team_id = %s", (team_id,))
        cursor.execute("DELETE FROM players WHERE team_id = %s", (team_id,))
        cursor.execute(
            "DELETE FROM teams WHERE id = %s AND owner_id = %s", (team_id, user_id)
        )
    # transakcija je prosla -> tek sada brisemo fajlove sa diska
    for f in files:
        remove_photo_file(f)
    invalidate_progress(team_id)
