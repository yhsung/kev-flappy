"""Serve the Flappy Bird GUI (web/index.html) and bridge decisions to local Kev.
Open http://127.0.0.1:8010/?agent=kev  (without ?agent it is the normal human game)."""
import json, time, argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from server import ask_kev_off

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8010)
ap.add_argument("--thr", type=float, default=0.5, help="flap if P(flap) >= thr (0.8B: ~0.45)")
ap.add_argument("--kev-url", default="http://127.0.0.1:8009")
args = ap.parse_args()
html = (Path(__file__).parent / "web" / "index.html").read_bytes()
scores = []

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, o):
        b = json.dumps(o).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        self.send_response(200); self.send_header("content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(html)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        if self.path == "/decide":
            p, ms = ask_kev_off(args.kev_url, body["off"]); self._json({"p": p, "ms": ms, "thr": args.thr})
        else:
            scores.append(body["score"])
            print(f"game {len(scores)}: score {body['score']}  best {max(scores)}  mean {sum(scores)/len(scores):.1f}", flush=True)
            self._json({})

print(f"open http://127.0.0.1:{args.port}/?agent=kev", flush=True)
ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()
