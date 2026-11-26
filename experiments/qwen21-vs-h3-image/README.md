# Qwen-Image 2.1 vs p-h3-image：文字渲染 / 分辨率 / 指令编辑三组对照

中文 | [English](README.en.md)

## 先读这三份

| 文档 | 内容 |
|---|---|
| [模型理解](https://github.com/mafeis/ai-test-lab/blob/main/docs/model-understanding.md) | 两个模型的机制差异、各自的脾气、哪条路会撞墙 |
| [踩坑过程](https://github.com/mafeis/ai-test-lab/blob/main/docs/probe-log.md) | 按时间记的弯路，含三次链路返工和各自的验证手段 |
| [最佳方案](https://github.com/mafeis/ai-test-lab/blob/main/docs/best-pipeline.md) | 四条按目的分派的配方，参数是测出来的甜点 |

成品见[作品页](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-showcase)：h3 出底 → Qwen 定点修 → Qwen 排字海报。

四个测试共用同一批提示词与同一套调度脚本（[code/](../../code/)），各自结论单独成页：
[能力全景](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-capability) ·
[文字渲染](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-text-render) ·
[分辨率扫描](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-res-sweep) ·
[指令编辑](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-instruction-edit)

## 一句话结论

两家强项几乎不重叠：**要在图里写中文用 Qwen，要改背景和拍质感的画面用 h3，改颜色且要保版型回来用 Qwen。** 两家的分辨率甜点都是 2MP，1MP 以下不可交稿。

## 环境与复现

| 项 | 值 |
|---|---|
| 实例 | 本地 ComfyUI `100.122.17.21:8188`（ComfyUI 0.45.3） |
| Qwen 权重 | `qwen_image_2.1_turbo_int8_convrot`（文生图 8 步）· `qwen-image-2.1-UC-fp8`（编辑 20 步） |
| h3 权重 | `p-h3-image_int8_convrot` ＋ `p-h3-image_text_encoder_int8_convrot` ＋ `p-h3-image_vae_int8_convrot` |
| seed | 91720260（全组固定） |
| 脚本 | `code/run.py`（文生图）· `code/sweep_res.py`（分辨率）· `code/edit.py` / `code/h3edit.py`（编辑） |

## 零、成品作品（[页面](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-showcase)）

照 best-pipeline 的配方走完整流程，证明结论能落成作品：

| 步 | 谁 | 做了什么 |
|---|---|---|
| 1 | h3（配方 B） | 1632×1216 雨夜街底图，长提示词逐元素落实 |
| 2 | Qwen（配方 C） | denoise 1.0 只把透明伞换成红油纸伞；招牌伪字、蒸汽、反光、行人都保留 |
| 3 | h3（配方 B） | 1216×1632 雪寺人像底图 |
| 4 | Qwen（配方 C） | 只加一对银耳环，脸/刘海/围巾/衣领/背景逐项一致 |
| 5 | Qwen（配方 A） | 纯字海报「雨夜归人」＋英文副题＋署名，字全对 |
| 6 | Qwen（配方 A 叠在定稿上） | 定稿直接排成封面海报，画面与人物不动、标题与署名全对 |

同题还留了两张一次出对照：h3 提示词直接写红油纸伞也能一次给对——**能一次写准就别两段**，两段式省在"不想重跑整张、只补一处"。

## 一、能力全景（[页面](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-capability)）

最能代表两家本事与短板的五题：写字、长场景、水彩化、加围巾、改标题。

| # | 题目 | Qwen | h3 |
|---|---|---|---|
| ① | 纸条上写「山高水长」 | ✅ 字对，但自作主张多写几行 | ✅ 只写四字，排版干净 ★ |
| ② | 长提示词搭书店场景 | ⚠️ 元素齐但挤成一面墙 | ✅ 窗/光柱/书堆全落实 ★ |
| ③ | 整图重绘成水彩 | ⚠️ 像加滤镜 | ✅ 真水彩 ★ |
| ④ | 脖子上加围巾 | ✅ 人物纹丝不动 ★ | ⚠️ 围巾好，人整个重画 |
| ⑤ | 把海报标题换成「星海之夜」 | ❌ 0.55–1.0 三档都不改字 | ✅ 字改了，人物被换掉、小字乱码 ★ |

用法：**要保原图 → Qwen；要画面和风格 → h3。** 两家各有一条硬失败项，不过题。

逐张看图见[页面](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-capability)。

## 二、文字渲染（[页面](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-text-render)）

3 个题材 × 2 家 = 4 张带字图 + 4 张对照，海报另换 seed 复现一次。

| 题材 | Qwen-Image 2.1 | p-h3-image |
|---|---|---|
| 演唱会海报 | ✅ 标题／副标题／三行场馆信息全对 | ❌ 「梅赛德斯**奔驰**文化中心」→「拿驼」，换 seed 仍错同一处 |
| 手写便条 | ✅ 「记得**带上荧光棒**」全对 | ❌ 「带**圭**」「荧光**杯**」，笔触更真但字义错 |
| 舞台人像（无字对照） | 面偏写实、手部略糙 | 灯光与布料质感更细，但发尾断口、手部粘连 |

h3 的错字不是抽卡：同 seed、换 seed 都错在同一个词，重跑救不回来。
结论：**带字的版面直接派 Qwen**，h3 出图后必须过一遍人工校对。

## 三、分辨率扫描（[页面](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-res-sweep)）

480×640 → 1728×2304 五档，只改画幅。

| 档位 | Qwen 耗时 | h3 耗时 | 文件 Qwen / h3 |
|---|---|---|---|
| 0.3MP 480×640 | 4.1s | 7.2s | 409 / 429 KB |
| 0.6MP 672×896 | 5.1s | 37.7s¹ | 727 / 823 KB |
| 1.0MP 864×1152 | 16.8s | 18.4s | 1185 / 1328 KB |
| 2.0MP 1216×1632 | 17.5s | 19.9s | 2555 / 2478 KB |
| 4.0MP 1728×2304 | 31.6s | 19.4s | 4800 / 4933 KB |

¹ h3 0.6MP 那一档撞上排队异常，正常应在 18s 上下。

- 拐点都在 1MP，最优档都是 2MP：1MP 以下脸部塌陷，2MP 起面部与配饰细节同时到位，耗时只微增。
- h3 在 1MP 以上耗时封顶（18–20s）；Qwen 4MP 要多付 80% 时间。要印大图选 h3 更省。
- 构图习惯不同：qwen 1MP 起就全身入景、人小；h3 一直半身特写。

## 四、指令编辑（[页面](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-instruction-edit)）

同一源图（[source.png](instruction-edit/source.png)）＋ 同一句指令，三家各三条。

| 指令 | Qwen-Image 2.1 | p-h3-image |
|---|---|---|
| 只改裙色为暗红天鹅绒 | ✅ 整裙改色、背景锁定 | ⚠️ 颜色对，版型走样（短裙、镶边消失、换松糕鞋） |
| 加黑贝雷帽＋银胸针 | ⚠️ 戴上了，帽子偏小偏歪 | ✅ 帽子与胸针更真，但整张画风变了 |
| 换夜街霓虹背景 | ❌ 几乎没换，只调亮了原舞台 | ✅ 霓虹街景＋虚化路人，人物完整保留（招牌是乱码字） |

实现要点（踩过的坑）：

1. **Qwen 编辑的 denoise 必须 1.0**：0.85 只浅浅偏红、0.9 半改，走 `TextEncodeQwenImageEditPlus`（image1 通道）＋ `VAEEncode` 源图。
2. **h3 编辑不能跳过 prompt 上采样器**：直接传原句会整张重画、人物都换掉。要走进 `<Picture 1>: …Edit <Picture 1>. {请求}` 模板，经 `p-h3-image_prompt_upsampler` 转写成编辑简报再送 `PH3ImageConditioning`。
3. h3 参考图按 4MP 缩放喂入，输出尺寸显式给 672×896，别让它跟随参考图跑成 2912²。

## 资产清单

```
showcase/           1_street_base_h3 1_street_fixed_qwen 2_portrait_base_h3
                    2_portrait_fixed_qwen 3_poster_qwen 4_street_qwen
                    5_street_direct_h3 6_street_poster_qwen
capability/         c1_text c2_scene c3_i2i c4_scarf c5_textedit × {qwen,h3}
text-render/        qwen_poster(.png/_2) h3_poster(_2) qwen_note h3_note qwen_stage h3_stage
res-sweep/          {qwen,h3}_mp{0.3,0.6,1.0,2.0,4.0}_00001_.png
instruction-edit/   source.png + {qwen,h3}_{red,hat,bg}.png
prompts             idol-stage.txt poster.txt note.txt edit-{red,hat,bg}.txt c{1-text,3-i2i,4-scarf,5-text}.txt show-{1-base,1-direct,1-fix,2-base,2-fix,3-poster,4-combo}.txt
```

调度脚本一并留在仓库 `code/` 下，改 `prompts/` 里的文本即可原样复跑。
