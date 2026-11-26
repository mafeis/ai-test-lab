#!/usr/bin/env python3
"""Resolution sweep, 3:4 portrait, fixed prompt/seed. Areas 0.3-4 MP."""
import subprocess
import sys

AREAS = [
    ("mp0.3", 480, 640),
    ("mp0.6", 672, 896),
    ("mp1.0", 864, 1152),
    ("mp2.0", 1216, 1632),
    ("mp4.0", 1728, 2304),
]

if __name__ == "__main__":
    who, out, tag = sys.argv[1], sys.argv[2], sys.argv[3]
    for label, w, h in AREAS:
        cmd = [sys.executable, "code/run.py", who, "--prompt-file", "experiments/qwen21-vs-h3-image/idol-stage.txt",
               "--width", str(w), "--height", str(h), "--out", out, "--tag", "%s_%s" % (tag, label)]
        if who == "qwen":
            cmd += ["--model", "turbo"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip()[-600:], flush=True)
