# 测试过程记录：一步步趟出来的坑

> 按时间顺序记，包括走错的弯路。下次接新模型照这个流程走能省很多时间——重点是**每一步的验证手段**。

## 0. 先确认能力边界

- `list_models` 翻出可用权重：`qwen-image-2.1-UC-fp8`、`qwen_image_2.1_turbo_int8_convrot`、`p-h3-image_int8_convrot` 及其配套 encoder/vae。
- 关键发现：h3 的图像链路**不在 MCP 里**（MCP 只有 qwen 的 t2i/edit/compose）。h3 只能自己拼 API 工作流。
- 从 `/tmp/oinfo.json`（`/object_info` 全量）读出 `PH3ImageConditioning` 的入参和 tooltip：它自己产出 conditioning + latent，要求前面挂 `ModelSamplingMiniMaxH3`（即 `MiniMaxH3SigmaShift`）。

## 1. 探通最小链路（每类先打一张）

| 类型 | 第一次结果 |
|---|---|
| qwen 文生图 | 672×896 13.3s，正常 |
| h3 文生图 | 1024×1536 9.5s，正常 |

两张都能出，先确认耗时量级和构图习惯，再批量。

## 2. 编辑链路：连错三次

这是最花时间的一段，把三次错误记下来：

### 错误一：qwen 用空 latent 配 denoise

第一版 `wf_qwen_edit` 用的是 `EmptyLatentImage` + denoise 0.6。出来是**一群鸟**——源图信息根本没进潜空间，模型把它当纯文生图在跑。

修法：照 MCP 里 `wf_image_edit` 的成熟实现，用 `TextEncodeQwenImageEditPlus`（image1 通道吃源图）＋ `VAEEncode` 源图作 latent。**denoise 是相对源图 latent 的，不是相对的空白。**

### 错误二：h3 直接传原句

`PH3ImageConditioning` 收到英文指令后，输出是**另一个人**。原因：跳过了 prompt 上采样器，也没有按 `<Picture 1>` 模板给指令。

修法：完整复刻 `/tmp/wf.json` 模板——`TextGenerate` 上采样器吃 1MP 版参考图，模板串是 `Edit <Picture 1>. {请求}`，输出接 `PH3ImageConditioning.prompt`；参考图另走 4MP 缩放进 `images.image_1`。

### 错误三：qwen 的 denoise 全设太低

按 MCP 的 preset=medium（0.6）跑编辑，三条题全部"没改"。扫 0.55→0.75→0.85→0.9→1.0 才看清规律：**0.9 以下等于没改，1.0 才干净**。

教训：qwen 的 preset 是给"微调"用的，做明确的指令编辑必须 1.0。

## 3. 每类测试的验证手段

| 目的 | 怎么验 |
|---|---|
| 文字准不准 | 出图后裁切文字区域、2 倍放大逐字读；再换 seed 重跑一次看是否复现 |
| 分辨率够不够 | 每档看脸部/布料纹理，同时记耗时和文件字节数 |
| 编辑保不保人 | 和源图逐项比对脸、发型、裙摆、背景 |
| 结论可信不可信 | 同条件至少两条，异常值（如 h3 0.6MP 37.7s）单独标注不当基准 |

## 4. 页面侧踩的坑

- 图片页只支持 `compare-gallery`，普通 `gallery` 类型直接不渲染 → 补了图集分支和 `.grid` 样式；HTML 换了版本号绕过缓存才生效。
- `.en.json` 不是自动加载的，中文页只读 `<id>.json`；但仓库约定要成对维护，所以四组都补了真翻译。
- JSON 里 `"stats"` 是数组套数组，手改时漏一个 `},` 写成 `},` 前少 `]`，`json.load` 直接报错——改完必跑一遍 `json.load` 全量校验。

## 5. 时间账

- 总出图约 60 张，有效入站在 35 张以上。
- 无效产出主要来自编辑链路的三次返工，占了一半以上时间。
- **如果重来**：第一步就该读 MCP 里已跑通的 `wf_image_edit`，而不是照节点签名自己拼；h3 则该直接从官方模板 JSON 抄图，不要凭 tooltip 猜。
