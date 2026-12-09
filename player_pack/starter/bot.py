"""Minimal runnable entrant. Replace choose() with your strategy."""
import json
import sys


def choose(state):
    return {"type": "STAY"}


if __name__ == "__main__":
    print('{"ready":1}', flush=True)
    for line in sys.stdin:
        print(json.dumps(choose(json.loads(line))), flush=True)
