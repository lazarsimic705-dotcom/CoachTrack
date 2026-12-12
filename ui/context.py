

class Context:
    def __init__(self, root, user_id, get_team_id, on_stats_changed):
        self.root = root                          # glavni prozor (roditelj za dijaloge)
        self.user_id = user_id                    # prijavljeni korisnik
        self.get_team_id = get_team_id            # funkcija: id izabranog tima ili None
        self.on_stats_changed = on_stats_changed  # pozvati posle izmene koja utice na statistiku