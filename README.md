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
Zero-shot Kev-4B scores ~0 (dies in 10-20 steps). Kev is a text classifier, not a control policy. Next: better state prompts, then fine-tune on heuristic-labelled states (see Kev's training docs).
