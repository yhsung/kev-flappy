"""Offline: label states with heuristic, measure Kev accuracy/AUC per prompt variant."""
import json, random, sys, time, urllib.request
from server import Game, heuristic, BIRD_X

def collect(n, seed=0):
    random.seed(seed); out = []
    while len(out) < n:
        g = Game(seed=random.random()); steps = 0
        while g.alive and steps < 400 and len(out) < n:
            y = heuristic(g)[0]
            if random.random() < .3: y = random.choice([0., 1.])  # explore: off-policy states
            if random.random() < .4: p=g.next_pipe(); out.append(({'off':round(g.y-p['gap_y']),'dist':round(p['x']-BIRD_X),'vy':round(-g.vy),'y':round(g.y)}, g.label()))
            g.step(y >= .5); steps += 1
    return out

def ask(state, instr, url="http://127.0.0.1:8009"):
    body = {"state": state, "model": "kev-latest", "questions": {"q": {"type": "noul", "instructions": instr}}}
    r = urllib.request.Request(url + "/v1/systemone", json.dumps(body).encode(), {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=60))["answers"]["q"]["noul"]

def auc(ps, ys):
    pos = [p for p, y in zip(ps, ys) if y]; neg = [p for p, y in zip(ps, ys) if not y]
    return sum((a > b) + .5 * (a == b) for a in pos for b in neg) / (len(pos) * len(neg))


def v_orig(f):
    pos = "%d px BELOW the gap center" % f["off"] if f["off"] > 0 else "%d px ABOVE the gap center" % -f["off"]
    return f"Flappy Bird. The bird is {pos} of the next pipe, {max(f['dist'],0)} px ahead. Vertical speed {f['vy']} px/s (positive = up)."
def v_simple(f):
    d = "below" if f["off"] > 0 else "above"
    return f"The bird is {abs(f['off'])} pixels {d} the center of the gap."
def v_pred(f):  # predicted offset after 0.3s of free fall
    pred = f["off"] - f["vy"] * .3 + 450 * .09
    d = "below" if pred > 0 else "above"
    return f"Right now the bird is {abs(f['off'])} pixels {'below' if f['off']>0 else 'above'} the gap center. In 0.3 seconds, if it does nothing, it will be {abs(round(pred))} pixels {d} the gap center."
INSTR = "Is the bird below the center of the gap, so that it should flap to go up?"
INSTR2 = "Will the bird end up below the gap center, so it must flap now?"
VARIANTS = {"orig": (v_orig, "Should the bird flap right now to move up toward the gap center?"),
            "simple": (v_simple, INSTR), "pred": (v_pred, INSTR2)}

if __name__ == "__main__":
    data = collect(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
    ys = [y for _, y in data]; print("n", len(ys), "flap rate", round(sum(ys) / len(ys), 2), flush=True)
    for name, (fmt, instr) in VARIANTS.items():
        t = time.time(); ps = [ask(fmt(f), instr) for f, _ in data]
        best = max((sum((p >= th) == y for p, y in zip(ps, ys)) / len(ys), th) for th in [i/20 for i in range(1, 20)])
        print(f"{name}: AUC {auc(ps, ys):.3f}  acc@0.5 {sum((p>=.5)==y for p,y in zip(ps,ys))/len(ys):.2f}  best acc {best[0]:.2f}@{best[1]}  ({time.time()-t:.0f}s)", flush=True)
