#!/usr/bin/env python3
"""Batch driver: runs the sweep defined in code/plan.json entries by name."""
import json
import subprocess
import sys

CELLS = {
    "A-poster": {
        "qwen": ["qwen", "--prompt-file", "experiments/qwen21-vs-h3-image/poster.txt", "--width", "832", "--height", "1216", "--model", "turbo"],
        "h3": ["h3", "--prompt-file", "experiments/qwen21-vs-h3-image/poster.txt", "--width", "1024", "--height", "1536"],
    },
    "A-note": {
        "qwen": ["qwen", "--prompt-file", "experiments/qwen21-vs-h3-image/note.txt", "--width", "832", "--height", "1216", "--model", "turbo"],
        "h3": ["h3", "--prompt-file", "experiments/qwen21-vs-h3-image/note.txt", "--width", "1024", "--height", "1536"],
    },
    "A-stage": {
        "qwen": ["qwen", "--prompt-file", "experiments/qwen21-vs-h3-image/idol-stage.txt", "--width", "832", "--height", "1216", "--model", "turbo"],
        "h3": ["h3", "--prompt-file", "experiments/qwen21-vs-h3-image/idol-stage.txt", "--width", "1024", "--height", "1536"],
    },
}

if __name__ == "__main__":
    cell = sys.argv[1]
    out = sys.argv[2]
    tag = sys.argv[3]
    for who, args in CELLS[cell].items():
        cmd = [sys.executable, "code/run.py", *args, "--out", out, "--tag", tag]
        print("RUN", " ".join(cmd), flush=True)
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip()[-800:], flush=True)
