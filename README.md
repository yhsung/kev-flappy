# kev-flappy

Local [Kev](https://github.com/jaredpalmer/kev) (Kev-4B on MLX) plays Flappy Bird; live view in the browser.

Each decision (every 0.1 s of game time) asks Kev a yes/no `noul` question: "should the bird flap?" `P(flap) >= 0.5` flaps. The sim pauses while Kev thinks. The browser shows the game over SSE with score, latency and P(flap).

## Run
```bash
git clone https://github.com/jaredpalmer/kev.git vendor/kev && cd vendor/kev
HF_HOME=/Volumes/Samsung980/hf-home uv run --extra serve python -m kev.serve --run jaredpalmer/kev-4b --port 8009
# other terminal, repo root:
python3 server.py --policy kev        # open http://127.0.0.1:8010
python3 server.py --policy heuristic  # sanity baseline, no model
```

## Status
- v0 (verbose prompt, 0.5 threshold): score 0 in 9/9 games. Kev ranked states well (AUC 0.94) but said "yes" to almost everything, so the 0.5 cut-off failed.
- v1 (short prompt, see `eval_prompts.py`): on 60 labelled states, 98% agreement with the rule policy (AUC 0.997) vs 23% before. A "predict 0.3 s ahead" prompt was worse (AUC 0.54). ~150 ms per decision. Live: score 23+ and still alive in the first game.
- Lesson: give a classifier like Kev one clean quantity (offset to gap center), not a paragraph.
- Caveat: Kev now imitates the rule policy; it does not outperform it.
