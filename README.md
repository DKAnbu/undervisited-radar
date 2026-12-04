# Undervisited Radar - Rank the Next

Roblox Game Breakout Predictor that predicts which games under 25k visits will reach 100k visits within 30 days.

## How to Run

The bot reads input from `MAKEFUN_INPUT_DIR` (defaults to `input/`) and writes output to `MAKEFUN_OUTPUT_DIR` (defaults to `output/`). It expects input files with `.in` extension and writes output files with `.out` extension using the same base name.

For local testing:
```bash
python3 main.py
```

For competition grading:
```bash
export MAKEFUN_INPUT_DIR="/path/to/input"
export MAKEFUN_OUTPUT_DIR="/path/to/output"
python3 main.py
```

## License

MIT License