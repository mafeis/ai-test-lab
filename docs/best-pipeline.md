# 最佳方案：按目的分派的四条配方

> 这四份配方都来自实测跑通的链路，参数是测出来的甜点，不是默认值。成品见 [作品页](https://mafeis.github.io/ai-test-lab/gallery.html#qwen21-h3-showcase)。

## 总原则

1. **按"要不要保住原图"分派**：保住 → Qwen；整张重来 → h3。
2. **画幅一律 2MP**（1632×1216 横 / 1216×1632 竖）。1MP 以下交不了稿，4MP 只在印刷时用。
3. **任何带字的图都过一遍校对**；h3 的招牌/小字必定乱码，宁可选无字背景。
4. 两家拼在一条线上：h3 出画面和风格，Qwen 在既有画面上做定点修改。

## 配方 A：文生图 · 带中文版面 → Qwen

| 参数 | 值 |
|---|---|
| 权重 | `qwen_image_2.1_turbo_int8_convrot` |
| 节点 | UNET → `QwenImage21Cache` → KSampler；`TextEncodeQwenImage21` 出正负条件 |
| 采样 | 8 步 · cfg 1.0 · euler · simple · denoise 1.0 · seed 固定 |
| 尺寸 | 1216×1632（竖）/ 1632×1216（横） |
| 耗时 | 2MP 约 17.5s |

要点：提示词里把版面结构写清楚（"大标题在上、三行小字在左下"），字号和位置词能显著提升排布质量。**它仍可能自行加字**，出图后核对，多出来的字裁掉或后期盖掉。

## 配方 B：文生图 · 场景与风格 → h3

| 参数 | 值 |
|---|---|
| 权重 | `p-h3-image_int8_convrot` ＋ `p-h3-image_text_encoder_int8_convrot` |
| 节点 | UNET → `MiniMaxH3SigmaShift(1.0,1.0)` → `BasicGuider`；`PH3ImageConditioning` 出条件＋latent |
| 采样 | `SamplerCustomAdvanced` ＋ `ManualSigmas` 固定 8 步表 ＋ euler ＋ `RandomNoise` |
| 尺寸 | 1632×1216 / 1216×1632，**显式给** |
| 耗时 | 2MP 约 20s，4MP 也不慢 |

固定 8 步 sigma 表（勿改）：

```
1.0, 0.984753, 0.967905, 0.951688, 0.925372, 0.881923, 0.810083, 0.528718, 0.0
```

要点：长提示词里逐个列元素（窗、光柱、书堆、梯子）它就逐个给，还原度是所有配方里最高的。**不要指望它保住某张具体参考图。**

## 配方 C：定点编辑 · 保人物 → Qwen

| 参数 | 值 |
|---|---|
| 权重 | `qwen-image-2.1-UC-fp8` |
| 节点 | `LoadImage` → `ImageScale`(目标尺寸) → 同时进 `TextEncodeQwenImageEditPlus.image1` 和 `VAEEncode.pixels` |
| 采样 | 20 步 · cfg 1.0 · euler · simple · **denoise 1.0** |
| 指令写法 | 明确"改什么"＋"哪些保持不变" |

要点：
- **低于 0.9 等于没改。**
- 保真度随 denoise 上升而下降，1.0 是"能改干净"的下限，别指望更好的保真。
- 适合换色、加配饰、局部替换；**不适合换背景、不适合改字。**

## 配方 D：整图重绘 · 换背景/换风格 → h3

| 参数 | 值 |
|---|---|
| 权重 | 同配方 B |
| 条件 | `PH3ImageConditioning.images = {image_1: 4MP 缩放后的源图}`，`clip` 走上采样器输出 |
| 上采样 | `TextGenerate`（`p-h3-image_prompt_upsampler`）＋ 模板 `Edit <Picture 1>. {请求}`，vision 图给 1MP |
| 尺寸 | 显式给，和源图同比例 |

要点：
- 一定是整图重生，**别指望保住脸和款式**。
- 背景里的招牌、标题位置的小字会变伪字，出图后校对或后期贴字。

## 组合流程（推荐）

```
h3 出场景底图（配方 B）
   ↓  选出满意的底
Qwen 定点修（配方 C：换色 / 加配饰 / 修手）
   ↓
需要文字 → Qwen 重排一版纯文字版（配方 A），或直接后期排版
   ↓
校对文字 · 收 2MP 成品
```

已知撞墙组合：让 h3 保款式、让 Qwen 改文案——两者都会失败。
