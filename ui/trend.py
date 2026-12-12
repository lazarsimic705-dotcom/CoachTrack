

def trend_of(pct_recent, pct_prev, c_recent, c_prev):
    """Vraća (ocena, tekst)"""
    if pct_prev is None:
        return 0, "— nema dovoljno podataka"
    score = 0
    diff = pct_recent - pct_prev
    if diff >= 10:
        score += 1
    elif diff <= -10:
        score -= 1
    if c_recent > c_prev:
        score += 1
    elif c_recent < c_prev:
        score -= 1
    if score > 0:
        return score, "↑ napreduje"
    if score < 0:
        return score, "↓ ne napreduje"
    return 0, "→ isto"