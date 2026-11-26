#!/usr/bin/env python3
"""Capability-set driver: one task per model strength, both models, same params.

Tasks:
  c1-t2i-text   文生图·纯文字排版（空白纸上写指定字）
  c2-t2i-scene  文生图·长提示词多元素构图
  c3-i2i        图生图·整张重绘为水彩风（保构图）
  c4-edit-local 编辑·局部加一条围巾（保人物）
  c5-edit-text  修改·把海报标题改字
"""
import subprocess
import sys

SEED = "91720260"
TASKS = {
    "c1-t2i-text": dict(kind="t2i", prompt="experiments/qwen21-vs-h3-image/c1-text.txt", w=832, h=1216),
    "c2-t2i-scene": dict(kind="t2i", prompt="experiments/qwen21-vs-h3-image/bookshop.txt", w=832, h=1216),
    "c3-i2i": dict(kind="h3edit", src="experiments/qwen21-vs-h3-image/instruction-edit/source.png",
                   prompt="experiments/qwen21-vs-h3-image/c3-i2i.txt", w=672, h=896),
    "c4-edit-local": dict(kind="h3edit", src="experiments/qwen21-vs-h3-image/instruction-edit/source.png",
                          prompt="experiments/qwen21-vs-h3-image/c4-scarf.txt", w=672, h=896),
    "c5-edit-text": dict(kind="h3edit", src="experiments/qwen21-vs-h3-image/instruction-edit/source_poster.png", prompt="experiments/qwen21-vs-h3-image/c5-text.txt", w=832, h=1216),
}


def run_qwen(t, task, out):
    if t["kind"] == "t2i":
        cmd = [sys.executable, "code/run.py", "qwen", "--prompt-file", t["prompt"],
               "--width", str(t["w"]), "--height", str(t["h"]), "--model", "turbo"]
    else:
        cmd = [sys.executable, "code/edit.py", "qwen", t["src"], t["prompt"],
               str(t["w"]), str(t["h"]), "1.0"]
    cmd += ["--out", out, "--tag", task + "_q"] if t["kind"] == "t2i" else [out, task + "_q"]
    return subprocess.run(cmd, capture_output=True, text=True)


def run_h3(t, task, out):
    if t["kind"] == "t2i":
        cmd = [sys.executable, "code/run.py", "h3", "--prompt-file", t["prompt"],
               "--width", str(t["w"]), "--height", str(t["h"])]
        cmd += ["--out", out, "--tag", task + "_h"]
    else:
        cmd = [sys.executable, "code/h3edit.py", t["src"], t["prompt"], out, task + "_h", "ups",
               str(t["w"]), str(t["h"])]
    return subprocess.run(cmd, capture_output=True, text=True)


if __name__ == "__main__":
    out = sys.argv[1]
    for task, t in TASKS.items():
        t = dict(t)
        for who, fn in (("qwen", run_qwen), ("h3", run_h3)):
            r = fn(t, task, out)
            print(task, who, (r.stdout.strip() or r.stderr.strip()[-400:]), flush=True)
