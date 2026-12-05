# kev-flappy

![GUI](docs/gui.png)

Local [Kev](https://github.com/jaredpalmer/kev) (Kev-4B on MLX) plays Flappy Bird; live view in the browser.

Each decision (every 0.1 s of game time) asks Kev a yes/no `noul` question: "should the bird flap?" `P(flap) >= 0.5` flaps. The sim pauses while Kev thinks. The browser shows the game over SSE with score, latency and P(flap).

## Run
```bash
git clone https://github.com/jaredpalmer/kev.git vendor/kev && cd vendor/kev
HF_HOME=/Volumes/Samsung980/hf-home uv run --extra serve python -m kev.serve --run jaredpalmer/kev-4b --port 8009
# other terminal, repo root:
python3 gui_server.py      # open http://127.0.0.1:8010/?agent=kev  (without ?agent = normal human game)
# old headless-sim viewer: python3 server.py --policy kev|heuristic
```

## Status
- v0 (verbose prompt, 0.5 threshold): score 0 in 9/9 games. Kev's AUC was fine (0.94) but its probabilities were miscalibrated for this task: it said "yes" to almost everything.
- v1 (short prompt, `eval_prompts.py`): on 60 labelled states, agreement with the rule policy 98% (AUC 0.997), vs 23% before. A "predict 0.3 s ahead" prompt was worse (AUC 0.54). Latency dropped to ~150 ms per decision.
- Lesson: for a classifier like Kev, give it one clean quantity (offset to gap center), not a paragraph.

## GUI (web/index.html)
`web/index.html` is the Near-Miss Flappy Bird page (copy of `../flappy-bird/index.html`) plus a small agent hook enabled by `?agent=kev`.
Each step the page freezes the world, POSTs the offset to the gap center to `gui_server.py`, which asks Kev; then it flaps if P(flap) >= 0.5 and lets the game run 50 ms. So the game looks slow-motion (~150 ms per Kev call) but latency never affects the physics.

This game is much harder than the first sim (gravity 1900, one flap rises ~71 px, gap tolerance ~ +-51 px). Kev flips at offset 0, so the page aims 30 px below gap center. `tune_sim.py` is a Python port of the physics used to grid-search that (ideal "flip at 0" controller: mean ~35 points, 12 seeds).
First live result in headless Chrome: score 9 and alive after 60 s.

## Kev-0.8B vs 4B (GUI)
| | Kev-4B | Kev-0.8B |
|---|---|---|
| latency / decision | ~150 ms | ~35-45 ms |
| P(flap) at offset <=0 / >=10 | ~0.2 / ~0.82 | ~0.31 / ~0.55 (narrow) |
| gui_server `--thr` | 0.5 | 0.45 |
| headless run | score 9 @ 60 s, alive | score 15 @ ~40 s, alive |

Run 0.8B: `kev.serve --run jaredpalmer/kev-0.8b --port 8009`, then `python3 gui_server.py --thr 0.45`. One run each, not statistics.
