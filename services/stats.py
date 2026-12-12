from .common import db, require_team

# Kes je u memoriji procesa. Brise se svaki put kad se promene podaci tima.
_progress_cache = {}


def invalidate_progress(team_id):
    for key in [k for k in _progress_cache if k[0] == team_id]:
        _progress_cache.pop(key, None)


def attendance_stats(user_id, team_id):
    with db() as cursor:
        require_team(cursor, user_id, team_id)
        cursor.execute(
            "SELECT p.id, p.name, "
            "  (SELECT COUNT(DISTINCT a2.training_id) "
            "     FROM attendance a2 JOIN trainings t2 ON t2.id = a2.training_id "
            "     WHERE t2.team_id = p.team_id) AS total, "
            "  COALESCE(SUM(a.present), 0) AS came "
            "FROM players p "
            "LEFT JOIN attendance a ON a.player_id = p.id "
            "WHERE p.team_id = %s "
            "GROUP BY p.id, p.name, p.team_id "
            "ORDER BY p.name",
            (team_id,),
        )
        rows = cursor.fetchall()

    result = []
    for player_id, name, total, came in rows:
        total, came = int(total), int(came)
        percent = round(came / total * 100) if total else None
        result.append((player_id, name, total, came, percent))
    return result


def goal_totals(user_id, team_id):
    with db() as cursor:
        require_team(cursor, user_id, team_id)
        cursor.execute(
            "SELECT m.player_id, SUM(m.goals), SUM(m.assists) "
            "FROM match_stats m JOIN players p ON p.id = m.player_id "
            "WHERE p.team_id = %s GROUP BY m.player_id",
            (team_id,),
        )
        rows = cursor.fetchall()
    return {pid: (int(goals), int(assists)) for pid, goals, assists in rows}


def progress_stats(user_id, team_id, n=5):
    # vlasnistvo se proverava uvek, a kes je samo za racunanje
    with db() as cursor:
        require_team(cursor, user_id, team_id)

    key = (team_id, n)
    cached = _progress_cache.get(key)
    if cached is not None:
        return list(cached)

    with db() as cursor:
        cursor.execute(
            "SELECT t.id FROM trainings t "
            "WHERE t.team_id = %s AND EXISTS (SELECT 1 FROM attendance a WHERE a.training_id = t.id) "
            "ORDER BY t.starts_at DESC, t.id DESC",
            (team_id,),
        )
        event_ids = [row[0] for row in cursor.fetchall()]

        cursor.execute("SELECT id, name FROM players WHERE team_id = %s ORDER BY name", (team_id,))
        players = cursor.fetchall()

        cursor.execute(
            "SELECT a.player_id, a.training_id, a.present "
            "FROM attendance a JOIN trainings t ON t.id = a.training_id WHERE t.team_id = %s",
            (team_id,),
        )
        present = {(pid, tid): bool(p) for pid, tid, p in cursor.fetchall()}

        cursor.execute(
            "SELECT m.player_id, m.training_id, m.goals + m.assists "
            "FROM match_stats m JOIN trainings t ON t.id = m.training_id WHERE t.team_id = %s",
            (team_id,),
        )
        contrib = {(pid, tid): int(c) for pid, tid, c in cursor.fetchall()}

    recent = set(event_ids[:n])
    previous = set(event_ids[n:2 * n])

    result = []
    for pid, name in players:
        came_recent = sum(1 for tid in recent if present.get((pid, tid)))
        came_prev = sum(1 for tid in previous if present.get((pid, tid)))
        pct_recent = round(came_recent / len(recent) * 100) if recent else None
        pct_prev = round(came_prev / len(previous) * 100) if previous else None
        c_recent = sum(contrib.get((pid, tid), 0) for tid in recent)
        c_prev = sum(contrib.get((pid, tid), 0) for tid in previous)
        result.append((pid, name, pct_recent, pct_prev, c_recent, c_prev))

    _progress_cache[key] = result
    return list(result)
