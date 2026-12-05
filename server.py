"""Kev plays Flappy Bird. Stdlib only.

Game sim runs here; each decision asks a local Kev (MLX) server a yes/no
question (`noul`). State is streamed to index.html over Server-Sent Events.
Sim is turn-based: it pauses while Kev thinks, then advances STEP_DT seconds.
"""
import argparse, json, random, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

W, H = 288, 420
BIRD_X, BIRD_R = 70, 11
GRAVITY, FLAP_V = 900.0, -270.0
PIPE_W, PIPE_SPEED, GAP, SPACING = 52, 110.0, 120, 170
SIM_DT, STEP_DT = 1 / 60, 0.1  # one decision every 0.1 s of game time


class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.reset()

    def reset(self):
        self.y, self.vy, self.score, self.alive = H / 2, 0.0, 0, True
        self.pipes = []
        x = W + 40
        for _ in range(3):
            self.pipes.append(self._pipe(x)); x += SPACING + PIPE_W

    def _pipe(self, x):
        return {"x": x, "gap_y": self.rng.randint(GAP // 2 + 50, H - 50 - GAP // 2), "passed": False}

    def next_pipe(self):
        return next(p for p in self.pipes if p["x"] + PIPE_W >= BIRD_X - BIRD_R)

    def step(self, flap):
        if flap:
            self.vy = FLAP_V
        for _ in range(round(STEP_DT / SIM_DT)):
            self.vy += GRAVITY * SIM_DT
            self.y += self.vy * SIM_DT
            for p in self.pipes:
                p["x"] -= PIPE_SPEED * SIM_DT
                if not p["passed"] and p["x"] + PIPE_W < BIRD_X:
                    p["passed"] = True; self.score += 1
            if self.pipes[0]["x"] + PIPE_W < 0:
                self.pipes.pop(0)
                self.pipes.append(self._pipe(self.pipes[-1]["x"] + SPACING + PIPE_W))
            if self.y - BIRD_R < 0 or self.y + BIRD_R > H:
                self.alive = False
            for p in self.pipes:
                if BIRD_X + BIRD_R > p["x"] and BIRD_X - BIRD_R < p["x"] + PIPE_W:
                    if self.y - BIRD_R < p["gap_y"] - GAP / 2 or self.y + BIRD_R > p["gap_y"] + GAP / 2:
                        self.alive = False
            if not self.alive:
                return

    def describe(self):
        """Natural-language state for Kev (variant 'simple': best in eval_prompts.py)."""
        off = round(self.y - self.next_pipe()["gap_y"])  # + = bird below gap center
        return f"The bird is {abs(off)} pixels {'below' if off > 0 else 'above'} the center of the gap."

    def label(self):
        return heuristic(self)[0] >= .5

    def describe_state(self):
        return self.describe()

    def snapshot(self):
        return {"w": W, "h": H, "bird": {"x": BIRD_X, "y": self.y, "r": BIRD_R, "vy": self.vy},
                "pipes": self.pipes, "pipe_w": PIPE_W, "gap": GAP, "score": self.score, "alive": self.alive}


def ask_kev(url, game):
    body = {"state": game.describe(), "model": "kev-latest", "questions": {"flap": {
        "type": "noul",
        "instructions": "Is the bird below the center of the gap, so that it should flap to go up?"}}}
    t = time.time()
    req = urllib.request.Request(url + "/v1/systemone", json.dumps(body).encode(),
                                 {"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        ans = json.load(r)["answers"]["flap"]["noul"]
    return ans, (time.time() - t) * 1000


def heuristic(game):
    p = game.next_pipe()
    return (1.0 if game.y > p["gap_y"] + 10 else 0.0), 0.0


class Hub:
    """Single shared run; broadcasts events to all SSE clients."""
    def __init__(self, args):
        self.args, self.clients, self.lock = args, [], threading.Lock()
        self.best, self.games = 0, 0

    def emit(self, ev):
        data = ("data: " + json.dumps(ev) + "\n\n").encode()
        with self.lock:
            for q in list(self.clients):
                try: q.write(data); q.flush()
                except Exception: self.clients.remove(q)

    def run(self):
        while True:
            g = Game(); self.games += 1
            decide = (lambda g: heuristic(g)) if self.args.policy == "heuristic" else (lambda g: ask_kev(self.args.kev_url, g))
            steps = 0
            while g.alive and steps < self.args.max_steps:
                try: p, ms = decide(g)
                except Exception as e:
                    self.emit({"error": str(e)}); time.sleep(2); continue
                g.step(p >= 0.5); steps += 1
                self.best = max(self.best, g.score)
                self.emit({**g.snapshot(), "p_flap": p, "latency_ms": ms, "best": self.best,
                           "game": self.games, "steps": steps, "policy": self.args.policy})
                if self.args.policy == "heuristic": time.sleep(STEP_DT)
            self.emit({**g.snapshot(), "p_flap": 0, "latency_ms": 0, "best": self.best,
                       "game": self.games, "steps": steps, "policy": self.args.policy, "over": True})
            print(f"game {self.games}: score {g.score} steps {steps}", flush=True)
            time.sleep(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8010)
    ap.add_argument("--kev-url", default="http://127.0.0.1:8009")
    ap.add_argument("--policy", choices=["kev", "heuristic"], default="kev")
    ap.add_argument("--max-steps", type=int, default=3000)
    args = ap.parse_args()
    hub, html = Hub(args), (Path(__file__).parent / "index.html").read_bytes()

    class H_(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path == "/events":
                self.send_response(200)
                self.send_header("content-type", "text/event-stream")
                self.send_header("cache-control", "no-cache"); self.end_headers()
                with hub.lock: hub.clients.append(self.wfile)
                while True: time.sleep(3600)
            self.send_response(200); self.send_header("content-type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(html)

    threading.Thread(target=hub.run, daemon=True).start()
    print(f"open http://127.0.0.1:{args.port}  (policy={args.policy})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), H_).serve_forever()


if __name__ == "__main__":
    main()


def ask_kev_off(url, off):
    """Same 'simple' prompt as Game.describe, from a raw offset (+ = bird below gap center)."""
    state = f"The bird is {abs(off)} pixels {'below' if off > 0 else 'above'} the center of the gap."
    body = {"state": state, "model": "kev-latest", "questions": {"flap": {"type": "noul",
            "instructions": "Is the bird below the center of the gap, so that it should flap to go up?"}}}
    t = time.time()
    req = urllib.request.Request(url + "/v1/systemone", json.dumps(body).encode(), {"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["answers"]["flap"]["noul"], (time.time() - t) * 1000
