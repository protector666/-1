"""Shared input decoding and geometry for the four house competitors."""
import json
import random
import sys

DIRECTIONS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))
CELLS = [(q, r) for q in range(-5, 6) for r in range(-5, 6) if abs(q+r) <= 5]
INDEX = {cell:i for i, cell in enumerate(CELLS)}
NEIGHBORS = [[INDEX[q+dq, r+dr] for dq,dr in DIRECTIONS if (q+dq,r+dr) in INDEX] for q,r in CELLS]


def distance(a, b):
    q,r = a[0]-b[0], a[1]-b[1]
    return max(abs(q), abs(r), abs(q+r))


def region(index, row, blocked):
    seen, stack = {index, blocked}, [index]
    size = 0
    while stack:
        i = stack.pop()
        size += 1
        for n in NEIGHBORS[i]:
            if n not in seen and row[n] >= "2":
                seen.add(n)
                stack.append(n)
    return size


def decide(style, obs):
    me = obs["players"][obs["you"]]
    q,r,z = me["q"],me["r"],me["layer"]
    row = obs["tiles"][z]
    enemies = [(p["q"],p["r"]) for p in obs["players"]
               if p["alive"] and p["seat"] != me["seat"] and p["layer"] == z]
    rng = random.Random((obs["seed"] * 401 + obs["tick"]) * 8 + me["seat"])
    best, move = None, {"type":"STAY"}
    for steps in (0, 1, 2):
        if steps == 2 and me["cd"]:
            continue
        for direction,(dq,dr) in enumerate(DIRECTIONS if steps else [(0,0)]):
            cell = q+dq*steps, r+dr*steps
            i = INDEX.get(cell)
            if i is None:
                continue
            landing = z
            while landing >= 0 and obs["tiles"][landing][i] <= "1":
                landing -= 1
            exits = sum(row[n] == "3" for n in NEIGHBORS[i])
            tie = rng.random()
            if style == "random_walker":
                detail = (row[i] == "3", steps == 1, tie)
            elif style == "space_maximizer":
                detail = (region(i,row,INDEX[q,r]), exits, steps == 1, tie)
            elif style == "island_cutter":
                nearest = min((distance(cell, e) for e in enemies), default=4)
                # Occupy a narrow bridge just ahead of a rival while keeping one exit.
                detail = (exits > 0, -abs(nearest-1), -abs(exits-2), row[i] == "3", steps == 1, tie)
            else:
                detail = (steps == 0 and row[i] == "2" and cell not in enemies,
                          distance(cell,(0,0)), exits > 0, steps == 1, tie)
            score = (landing, *detail)
            if best is None or score > best:
                best = score
                move = {"type":("STAY","MOVE","JUMP")[steps]}
                if steps:
                    move["dir"] = direction
    return move


def run(style):
    print('{"ready":1}', flush=True)
    for line in sys.stdin:
        print(json.dumps(decide(style,json.loads(line))), flush=True)
