# Qwen-Image 2.1 vs p-h3-image: text rendering / resolution / instruction editing

[中文](README.md)

## Read these three first

| Doc | Contents |
|---|---|
| [Model understanding](https://github.com/mafeis/ai-test-lab/blob/main/docs/model-understanding.md) | How the two mechanics differ, what each is like, which paths hit walls |
| [Probe log](https://github.com/mafeis/ai-test-lab/blob/main/docs/probe-log.md) | Detours in order, including three reworked pipelines and how each was verified |
| [Best pipeline](https://github.com/mafeis/ai-test-lab/blob/main/docs/best-pipeline.md) | Four recipes dispatched by purpose; the parameters are measured sweet spots |

Final pieces on the [showcase page](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-showcase): h3 base → Qwen local fix → Qwen lettered poster.

Four tests share one prompt set and one set of driver scripts ([code/](../../code/)); each has its own page:
[Capability panorama](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-capability) ·
[Text rendering](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-text-render) ·
[Resolution sweep](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-res-sweep) ·
[Instruction editing](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-instruction-edit)

## One-line conclusion

Their strengths barely overlap: **use Qwen to write Chinese into an image, h3 to restage a scene or a style, and Qwen again to change one thing while everything else stays.** Both bottom out at 2MP; nothing under 1MP is deliverable.

## Setup

| Item | Value |
|---|---|
| Instance | local ComfyUI `100.122.17.21:8188` (ComfyUI 0.45.3) |
| Qwen weights | `qwen_image_2.1_turbo_int8_convrot` (t2i, 8 steps) · `qwen-image-2.1-UC-fp8` (edit, 20 steps) |
| h3 weights | `p-h3-image_int8_convrot` + `p-h3-image_text_encoder_int8_convrot` + `p-h3-image_vae_int8_convrot` |
| Seed | 91720260 (fixed across all runs) |
| Scripts | `code/run.py` (t2i) · `code/sweep_res.py` (resolution) · `code/edit.py` / `code/h3edit.py` (editing) |

## 0. Showcase

| Step | Who | What |
|---|---|---|
| 1 | h3 (recipe B) | 1632x1216 rainy-street base, every element from the prompt |
| 2 | Qwen (recipe C) | denoise 1.0 swaps only the clear umbrella for a red oil-paper one; signage, steam, reflections, walker kept |
| 3 | h3 (recipe B) | 1216x1632 snowy-temple portrait base |
| 4 | Qwen (recipe C) | silver earrings only; face, fringe, scarf, collar, background unchanged |
| 5 | Qwen (recipe A) | typeset poster 雨夜归人 with English subline and credit, all correct |
| 6 | Qwen (recipe A over the final) | final laid out as a cover: picture and figure untouched, headline and credit correct |

One-shot controls included: asked directly for the oil-paper umbrella, h3 also gets it in one run — **skip the second pass when it works**, it pays off when you will not reroll the picture.

## 1. Capability panorama

Five tasks that show each model's strengths and failures: writing, a long-prompt scene, watercolour, adding a scarf, changing a headline.

| # | Task | Qwen | h3 |
|---|---|---|---|
| 1 | Write 山高水长 on a note | ✅ correct, but invents extra lines | ✅ only the four characters ★ |
| 2 | Build a bookshop from a long prompt | ⚠️ all elements, jammed into one wall | ✅ window, light shafts, book stacks ★ |
| 3 | Repaint the whole photo as watercolour | ⚠️ reads as a filter | ✅ real watercolour ★ |
| 4 | Put a scarf round her neck | ✅ person untouched ★ | ⚠️ scarf good, whole person redrawn |
| 5 | Change the headline to 星海之夜 | ❌ unchanged at denoise 0.55–1.0 | ✅ text changed, person swapped, small print garbled ★ |

Rule of thumb: **to keep the source, Qwen; for picture and style, h3.** Each has one hard failure.

## 2. Text rendering

3 subjects × 2 models, plus a second poster run to check reproducibility.

| Subject | Qwen-Image 2.1 | p-h3-image |
|---|---|---|
| Concert poster | ✅ all text correct | ❌ venue name mangled, same spot on a new seed |
| Handwritten note | ✅ correct | ❌ two wrong characters; nicer handwriting, wrong words |
| Stage portrait (no text) | plainer face, rougher hands | finer light and fabric, hair breaks off |

h3's errors are deterministic, not sampling noise — rerunning does not fix them.
**Give text layouts to Qwen**; anything h3 writes needs a proofread.

## 3. Resolution sweep

480×640 → 1728×2304, resolution only.

| Step | Qwen | h3 | File Qwen / h3 |
|---|---|---|---|
| 0.3MP | 4.1s | 7.2s | 409 / 429 KB |
| 0.6MP | 5.1s | 37.7s¹ | 727 / 823 KB |
| 1.0MP | 16.8s | 18.4s | 1185 / 1328 KB |
| 2.0MP | 17.5s | 19.9s | 2555 / 2478 KB |
| 4.0MP | 31.6s | 19.4s | 4800 / 4933 KB |

¹ queue outlier; normally ~18s.

Both turn the corner at 1MP and peak at 2MP. h3's time plateaus above 1MP while Qwen's keeps climbing; for large prints h3 is far cheaper. Qwen frames full-body from 1MP on, h3 stays on half-length portraits.

## 4. Instruction editing

Same source ([source.png](instruction-edit/source.png)) and same instruction, three edits each.

| Instruction | Qwen | h3 |
|---|---|---|
| Recolour the dress deep red velvet | ✅ whole dress, background locked | ⚠️ right colour, silhouette drifts (shorter skirt, trim gone) |
| Add a beret with a silver brooch | ⚠️ worn, small and crooked | ✅ convincing, but the whole rendering style changes |
| Swap in a neon night street | ❌ barely moved the background | ✅ street and blurred crowd in, subject intact (signs are gibberish) |

Gotchas:

1. **Qwen edits need denoise 1.0** — 0.85 barely tints, 0.9 is half-done. Go through `TextEncodeQwenImageEditPlus` (image1) + `VAEEncode` of the source.
2. **h3 must not skip the prompt upsampler** — a raw instruction repaints the whole image and swaps the person. Feed `<Picture 1>: …Edit <Picture 1>. {request}` through the `p-h3-image_prompt_upsampler` into `PH3ImageConditioning`.
3. h3 references are scaled to 4MP and the output size is passed explicitly at 672×896 so it does not follow the reference to 2912².

## Assets

```
showcase/           1_street_base_h3 1_street_fixed_qwen 2_portrait_base_h3
                    2_portrait_fixed_qwen 3_poster_qwen 4_street_qwen
                    5_street_direct_h3 6_street_poster_qwen
capability/         c1_text c2_scene c3_i2i c4_scarf c5_textedit × {qwen,h3}
text-render/        qwen_poster(.png/_2) h3_poster(_2) qwen_note h3_note qwen_stage h3_stage
res-sweep/          {qwen,h3}_mp{0.3,0.6,1.0,2.0,4.0}_00001_.png
instruction-edit/   source.png + {qwen,h3}_{red,hat,bg}.png
prompts             *.txt (idol-stage, poster, note, edit-*, c1–c5, show-*)
```

The driver scripts stay in `code/`; edit the text in `prompts/` to rerun as-is.
