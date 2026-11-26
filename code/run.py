#!/usr/bin/env python3
"""Test-run driver for ai-test-lab image sweeps (ComfyUI HTTP API, no MCP).

Usage:
  python3 run.py qwen --model turbo --width 672 --height 896 --out DIR --tag q1
  python3 run.py h3   --width 2048 --height 2048 --out DIR --tag h1
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

BASE = os.environ.get("COMFYUI_BASE", "http://100.122.17.21:8188")
SEED = 91720260

QWEN_UNETS = {
    "turbo": "qwen_image_2.1_turbo_int8_convrot.safetensors",
    "uc": "qwen-image-2.1-UC-fp8.safetensors",
    "int8": "qwen_image_2.1_int8_convrot.safetensors",
}


def req(path, payload=None, method=None, timeout=180):
    data = json.dumps(payload).encode() if payload is not None else None
    r = urllib.request.Request(BASE + path, data=data,
                               headers={"Content-Type": "application/json"} if data else {},
                               method=method)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return json.loads(resp.read())


def wf_qwen(prompt, w, h, steps, seed, prefix, unet):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_8b_int8_convrot.safetensors", "type": "qwen_image", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"}},
        "4": {"class_type": "TextEncodeQwenImage21", "inputs": {"clip": ["2", 0], "prompt": prompt, "negative_prompt": "", "resolution": max(w, h), "images": {}, "vae": ["3", 0]}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "6": {"class_type": "QwenImage21Cache", "inputs": {"model": ["1", 0], "device": "auto", "dtype": "default"}},
        "7": {"class_type": "KSampler", "inputs": {"model": ["6", 0], "seed": seed, "steps": steps, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "positive": ["4", 0], "negative": ["4", 1], "latent_image": ["5", 0], "denoise": 1.0}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["3", 0]}},
        "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": prefix}},
    }


H3_SIGMAS = "1.0, 0.984753, 0.967905, 0.951688, 0.925372, 0.881923, 0.810083, 0.528718, 0.0"


def wf_h3(prompt, w, h, steps, seed, prefix):
    sig = H3_SIGMAS
    if steps != 8:
        # resample the 8-step schedule into `steps` nodes by linear interpolation
        pts = [float(x) for x in H3_SIGMAS.split(",")]
        n = steps
        out = [pts[0]]
        for i in range(1, n):
            t = i / n * (len(pts) - 1)
            a, b = int(t), min(int(t) + 1, len(pts) - 1)
            out.append(pts[a] + (pts[b] - pts[a]) * (t - a))
        out.append(0.0)
        sig = ", ".join("%.6f" % x for x in out)
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "p-h3-image_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "p-h3-image_text_encoder_int8_convrot.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "p-h3-image_vae_int8_convrot.safetensors"}},
        "4": {"class_type": "MiniMaxH3SigmaShift", "inputs": {"model": ["1", 0], "shift_video": 1.0, "shift_audio": 1.0}},
        "5": {"class_type": "PH3ImageConditioning", "inputs": {"clip": ["2", 0], "prompt": prompt, "width": w, "height": h, "vae": ["3", 0]}},
        "6": {"class_type": "BasicGuider", "inputs": {"model": ["4", 0], "conditioning": ["5", 0]}},
        "7": {"class_type": "ManualSigmas", "inputs": {"sigmas": sig}},
        "8": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "9": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "10": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["9", 0], "guider": ["6", 0], "sampler": ["8", 0], "sigmas": ["7", 0], "latent_image": ["5", 1]}},
        "11": {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["3", 0]}},
        "12": {"class_type": "SaveImage", "inputs": {"images": ["11", 0], "filename_prefix": prefix}},
    }


def wait(pid, timeout=1800):
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = req("/history/" + pid)
        if pid in h:
            e = h[pid]
            if e.get("status", {}).get("status_str") == "error":
                raise RuntimeError(json.dumps(e["status"], ensure_ascii=False)[:2000])
            return e.get("outputs", {}), time.time() - t0
        time.sleep(1.0)
    raise TimeoutError(pid)


def download(name, subfolder, out_dir):
    q = urllib.parse.urlencode({"filename": name, "subfolder": subfolder, "type": "output"})
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, name)
    with urllib.request.urlopen(BASE + "/view?" + q, timeout=120) as r, open(dest, "wb") as f:
        f.write(r.read())
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["qwen", "h3"])
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--width", type=int, required=True)
    ap.add_argument("--height", type=int, required=True)
    ap.add_argument("--steps", type=int, default=None)
    ap.add_argument("--model", default="turbo")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()

    prompt = open(a.prompt_file, encoding="utf-8-sig").read().strip()
    if a.kind == "qwen":
        steps = a.steps or (8 if a.model == "turbo" else 30)
        g = wf_qwen(prompt, a.width, a.height, steps, a.seed, "lab_" + a.tag, QWEN_UNETS[a.model])
    else:
        g = wf_h3(prompt, a.width, a.height, a.steps or 8, a.seed, "lab_" + a.tag)

    cid = str(uuid.uuid4())
    pid = req("/prompt", {"prompt": g, "client_id": cid})["prompt_id"]
    outs, secs = wait(pid)
    files = outs["12"]["images"] if a.kind == "h3" else outs["9"]["images"]
    got = [download(f["filename"], f.get("subfolder", ""), a.out) for f in files]
    print(json.dumps({"tag": a.tag, "w": a.width, "h": a.height, "secs": round(secs, 1),
                      "files": got}, ensure_ascii=False))


if __name__ == "__main__":
    main()
