#!/usr/bin/env python3
"""Instruction-edit comparison: same source image + same instruction, both models.

qwen: TextEncodeQwenImageEditPlus + VAEEncode of the source (the MCP's proven path).
h3 : PH3ImageConditioning with the source anchored as image_1 reference latent.
"""
import json
import os
import sys
import uuid
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R


def upload(path):
    boundary = "----lab" + uuid.uuid4().hex
    with open(path, "rb") as f:
        data = f.read()
    body = ("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
            "Content-Type: image/png\r\n\r\n" % (boundary, os.path.basename(path))).encode()
    body += data + ("\r\n--%s\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--%s--\r\n"
                    % (boundary, boundary)).encode()
    r = urllib.request.Request(R.BASE + "/upload/image", data=body,
                               headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    with urllib.request.urlopen(r, timeout=120) as resp:
        return json.loads(resp.read())["name"]


def wf_qwen_edit(img, prompt, w, h, steps, seed, prefix, denoise=0.85):
    unet = R.QWEN_UNETS["uc"]
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_8b_int8_convrot.safetensors",
                                                    "type": "qwen_image", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"}},
        "4": {"class_type": "LoadImage", "inputs": {"image": img, "upload": "image"}},
        "5": {"class_type": "ImageScale", "inputs": {"image": ["4", 0], "upscale_method": "lanczos",
                                                    "width": w, "height": h, "crop": "center"}},
        "6": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["2", 0], "prompt": prompt,
                                                                     "vae": ["3", 0], "image1": ["5", 0]}},
        "7": {"class_type": "VAEEncode", "inputs": {"pixels": ["5", 0], "vae": ["3", 0]}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "seed": seed, "steps": steps, "cfg": 1.0,
                                                   "sampler_name": "euler", "scheduler": "simple",
                                                   "positive": ["6", 0], "negative": ["6", 0],
                                                   "latent_image": ["7", 0], "denoise": denoise}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }


def wf_h3_edit(img, prompt, w, h, steps, seed, prefix):
    g = R.wf_h3(prompt, w, h, steps, seed, prefix)
    g["13"] = {"class_type": "LoadImage", "inputs": {"image": img, "upload": "image"}}
    g["14"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["13", 0],
                "upscale_method": "lanczos", "megapixels": 1.0, "resolution_steps": 1}}
    g["5"]["inputs"]["images"] = {"image_1": ["14", 0]}
    g["5"]["inputs"]["width"] = w
    g["5"]["inputs"]["height"] = h
    return g


if __name__ == "__main__":
    who, src, prompt_file, w, h, out, tag = sys.argv[1:8]
    dn = float(sys.argv[8]) if len(sys.argv) > 8 else 0.85
    w, h = int(w), int(h)
    prompt = open(prompt_file, encoding="utf-8-sig").read().strip()
    name = upload(src)
    if who == "qwen":
        g, node = wf_qwen_edit(name, prompt, w, h, 20, R.SEED, "lab_" + tag, denoise=dn), "10"
    else:
        g, node = wf_h3_edit(name, prompt, w, h, 8, R.SEED, "lab_" + tag), "12"
    pid = R.req("/prompt", {"prompt": g, "client_id": str(uuid.uuid4())})["prompt_id"]
    outs, secs = R.wait(pid)
    files = [R.download(f["filename"], f.get("subfolder", ""), out) for f in outs[node]["images"]]
    print(json.dumps({"tag": tag, "secs": round(secs, 1), "files": files}, ensure_ascii=False))
