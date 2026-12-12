from .common import db, require_team, team_of_training
from .stats import invalidate_progress

EVENT_TYPES = ("trening", "utakmica")


# ---------- Treninzi ----------

def list_trainings(user_id, team_id):
    with db() as cursor:
        require_team(cursor, user_id, team_id)
        cursor.execute(
            "SELECT id, title, starts_at, duration_min, plan, event_type "
            "FROM trainings WHERE team_id = %s ORDER BY starts_at DESC",
            (team_id,),
        )
        return cursor.fetchall()


def upcoming_trainings(user_id, hours=24):
    with db() as cursor:
        cursor.execute(
            "SELECT t.starts_at, t.title, tm.name, t.event_type "
            "FROM trainings t JOIN teams tm ON tm.id = t.team_id "
            "WHERE tm.owner_id = %s "
            "AND t.starts_at BETWEEN NOW() AND DATE_ADD(NOW(), INTERVAL %s HOUR) "
            "ORDER BY t.starts_at",
            (user_id, hours),
        )
        return cursor.fetchall()


def create_training(user_id, team_id, title, starts_at, duration_min=90, plan="", event_type="trening"):
    title = title.strip()
    if not title:
        raise ValueError("Unesi naziv treninga.")
    if not 0 < duration_min <= 600:
        raise ValueError("Trajanje mora biti izmedju 1 i 600 minuta.")
    if event_type not in EVENT_TYPES:
        raise ValueError("Vrsta dogadjaja mora biti trening ili utakmica.")
    with db() as cursor:
        require_team(cursor, user_id, team_id)
        cursor.execute(
            "INSERT INTO trainings (team_id, title, starts_at, duration_min, plan, event_type) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (team_id, title, starts_at, duration_min, plan.strip() or None, event_type),
        )
    invalidate_progress(team_id)


def delete_training(user_id, training_id):
    with db() as cursor:
        team_id = team_of_training(cursor, user_id, training_id)
        cursor.execute("DELETE FROM attendance WHERE training_id = %s", (training_id,))
        cursor.execute("DELETE FROM match_stats WHERE training_id = %s", (training_id,))
        cursor.execute("DELETE FROM trainings WHERE id = %s", (training_id,))
    invalidate_progress(team_id)


# ---------- Prisustvo ----------

def get_attendance(user_id, training_id):
    with db() as cursor:
        team_of_training(cursor, user_id, training_id)
        cursor.execute(
            "SELECT p.id, p.name, a.present "
            "FROM trainings t "
            "JOIN players p ON p.team_id = t.team_id "
            "LEFT JOIN attendance a ON a.training_id = t.id AND a.player_id = p.id "
            "WHERE t.id = %s ORDER BY p.name",
            (training_id,),
        )
        return cursor.fetchall()


def save_attendance(user_id, training_id, present_ids):
    with db() as cursor:
        team_id = team_of_training(cursor, user_id, training_id)
        cursor.execute("SELECT id FROM players WHERE team_id = %s", (team_id,))
        player_ids = [row[0] for row in cursor.fetchall()]

        data = [(training_id, pid, pid in present_ids) for pid in player_ids]
        if data:
            cursor.executemany(
                "INSERT INTO attendance (training_id, player_id, present) VALUES (%s, %s, %s) "
                "ON DUPLICATE KEY UPDATE present = VALUES(present)",
                data,
            )
    invalidate_progress(team_id)


# ---------- Golovi i asistencije ----------

def get_match_stats(user_id, training_id):
    with db() as cursor:
        team_of_training(cursor, user_id, training_id)
        cursor.execute(
            "SELECT p.id, p.name, COALESCE(m.goals, 0), COALESCE(m.assists, 0) "
            "FROM trainings t "
            "JOIN players p ON p.team_id = t.team_id "
            "LEFT JOIN match_stats m ON m.training_id = t.id AND m.player_id = p.id "
            "WHERE t.id = %s ORDER BY p.name",
            (training_id,),
        )
        return cursor.fetchall()


def save_match_stats(user_id, training_id, values):
    for goals, assists in values.values():
        if goals < 0 or assists < 0:
            raise ValueError("Golovi i asistencije ne mogu biti negativni.")

    with db() as cursor:
        team_id = team_of_training(cursor, user_id, training_id)
        # samo igraci iz tima tog treninga
        cursor.execute("SELECT id FROM players WHERE team_id = %s", (team_id,))
        team_player_ids = {row[0] for row in cursor.fetchall()}

        data = [
            (training_id, pid, goals, assists)
            for pid, (goals, assists) in values.items()
            if pid in team_player_ids
        ]
        if data:
            cursor.executemany(
                "INSERT INTO match_stats (training_id, player_id, goals, assists) "
                "VALUES (%s, %s, %s, %s) "
                "ON DUPLICATE KEY UPDATE goals = VALUES(goals), assists = VALUES(assists)",
                data,
            )
    invalidate_progress(team_id)