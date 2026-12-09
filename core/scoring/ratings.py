from collections import Counter, defaultdict
from itertools import combinations


def score(games):
    totals = defaultdict(lambda: {"entries":0,"wins":0,"positions":0,"reasons":Counter()})
    rating = defaultdict(lambda: 1500.0)
    for game in games:
        rows = game["standings"]
        changes = Counter()
        for row in rows:
            stats = totals[row["bot"]]
            stats["entries"] += 1
            stats["wins"] += int(row["rank"] == 1)
            stats["positions"] += row["rank"]
            stats["reasons"][row["reason"]] += 1
        for first, second in combinations(rows, 2):
            a,b = first["bot"], second["bot"]
            if a == b:
                continue
            expected = 1 / (1 + 10 ** ((rating[b]-rating[a]) / 400))
            delta = 24 * (1 - expected) / (len(rows)-1)
            changes[a] += delta
            changes[b] -= delta
        for bot, delta in changes.items():
            copies = sum(p["bot"] == bot for p in rows)
            rating[bot] += delta / copies
    board = [{"bot":bot,"entries":s["entries"],"wins":s["wins"],
              "winRate":round(s["wins"]/s["entries"],5),"avgRank":round(s["positions"]/s["entries"],2),
              "elo":round(rating[bot],1),"reasons":dict(s["reasons"])} for bot,s in totals.items()]
    return sorted(board, key=lambda row:(-row["elo"], row["avgRank"], row["bot"]))
