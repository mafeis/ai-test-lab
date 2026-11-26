#!/usr/bin/env python3
"""Faithful copy of the p-h3-image edit template: prompt upsampler + PH3ImageConditioning."""
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R
import edit as E

UPS_TMPL = ("<|im_start|>user\n<Picture 1>: <|vision_start|><|image_pad|><|vision_end|>"
            "Edit <Picture 1>. {a}<|im_end|>\n<|im_start|>assistant\n thinking\n")


def build(img, request, w=0, h=0, steps=8, seed=R.SEED, prefix="lab_h3edit", upsampler=True):
    sig = R.H3_SIGMAS
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "p-h3-image_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "p-h3-image_text_encoder_int8_convrot.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "p-h3-image_vae_int8_convrot.safetensors"}},
        "4": {"class_type": "MiniMaxH3SigmaShift", "inputs": {"model": ["1", 0], "shift_video": 1.0, "shift_audio": 1.0}},
        "5": {"class_type": "PH3ImageConditioning", "inputs": {"clip": ["2", 0], "prompt": request, "width": w, "height": h, "vae": ["3", 0], "images": {"image_1": ["7", 0]}}},
        "6": {"class_type": "BasicGuider", "inputs": {"model": ["4", 0], "conditioning": ["5", 0]}},
        "7": {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["16", 0], "upscale_method": "lanczos", "megapixels": 4.0, "resolution_steps": 32}},
        "8": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "9": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "10": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["9", 0], "guider": ["6", 0], "sampler": ["8", 0], "sigmas": {"__sigmas__": sig}, "latent_image": ["5", 1]}},
        "11": {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["3", 0]}},
        "12": {"class_type": "SaveImage", "inputs": {"images": ["11", 0], "filename_prefix": prefix}},
        "16": {"class_type": "LoadImage", "inputs": {"image": img, "upload": "image"}},
    }
    g["10"]["inputs"]["sigmas"] = ["15", 0]
    g["15"] = {"class_type": "ManualSigmas", "inputs": {"sigmas": sig}}
    if upsampler:
        g["13"] = {"class_type": "CLIPLoader", "inputs": {"clip_name": "p-h3-image_prompt_upsampler_int8_convrot.safetensors", "type": "minimax", "device": "default"}}
        g["14"] = {"class_type": "TextGenerate", "inputs": {"clip": ["13", 0], "image": ["17", 0], "prompt": request,
                                                            "max_length": 3072, "sampling_mode": "off", "thinking": False,
                                                            "use_default_template": True, "mtp": "auto"}}
        g["17"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["16", 0], "upscale_method": "lanczos", "megapixels": 1.0, "resolution_steps": 1}}
        g["5"]["inputs"]["prompt"] = ["14", 0]
    return g


if __name__ == "__main__":
    src, prompt_file, out, tag = sys.argv[1:5]
    W, H = int(sys.argv[6]), int(sys.argv[7]) if len(sys.argv) > 7 else (0, 0)
    up = len(sys.argv) < 6 or sys.argv[5] != "noups"
    request = open(prompt_file, encoding="utf-8-sig").read().strip()
    name = E.upload(src)
    g = build(name, request, w=W, h=H, prefix="lab_" + tag, upsampler=up)
    pid = R.req("/prompt", {"prompt": g, "client_id": str(uuid.uuid4())})["prompt_id"]
    outs, secs = R.wait(pid)
    print(json.dumps({"tag": tag, "secs": round(secs, 1),
                      "files": [R.download(f["filename"], f.get("subfolder", ""), out) for f in outs["12"]["images"]]},
                     ensure_ascii=False))
