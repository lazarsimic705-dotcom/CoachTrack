from .common import db, require_team


def send_message(team_id, user_id, body):
    body = body.strip()
    if not body:
        raise ValueError("Upisi poruku.")
    if len(body) > 2000:
        raise ValueError("Poruka je predugacka (najvise 2000 znakova).")

    with db() as cursor:
        require_team(cursor, user_id, team_id)  # poruku pise samo vlasnik tima
        cursor.execute(
            "INSERT INTO messages (team_id, user_id, body) VALUES (%s, %s, %s)",
            (team_id, user_id, body),
        )


def list_messages(user_id, team_id, limit=100):
    with db() as cursor:
        require_team(cursor, user_id, team_id)
        cursor.execute(
            "SELECT m.id, u.name, m.body, m.created_at "
            "FROM messages m JOIN users u ON u.id = m.user_id "
            "WHERE m.team_id = %s ORDER BY m.created_at DESC, m.id DESC LIMIT %s",
            (team_id, limit),
        )
        return cursor.fetchall()


def delete_message(message_id, user_id):
    with db() as cursor:
        cursor.execute(
            "DELETE FROM messages WHERE id = %s AND user_id = %s", (message_id, user_id)
        )
