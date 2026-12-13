# 本地运行

## 在原 Windows 电脑重新启动

1. 打开 PowerShell 7。确认原项目目录、Python 3.12、Node.js 和 ComfyUI Portable 仍在原位置。保留 `data/studio/` 可继续查看原项目、批次和素材，保留 `data/comfy/` 可复用工作流输出。模型使用原 ComfyUI 模型目录。
2. 在项目目录运行以下命令。已有构建可以直接启动；仅在缺少构建时使用现有依赖构建。脚本会复用已响应的服务。

```powershell
Set-Location -LiteralPath 'D:\codex\项目2 图片与广告平台'
if (!(Test-Path frontend/dist/index.html)) {
    npm.cmd --prefix frontend run build
    if ($LASTEXITCODE -ne 0) { throw '前端构建失败，请检查现有 Node.js 环境和 frontend/node_modules。' }
}
pwsh.exe -NoProfile -ExecutionPolicy Bypass -File .code/start-studio.ps1
```

3. 等待脚本显示网页地址，再打开[工作台](http://127.0.0.1:5173/)或[商业广告](http://127.0.0.1:5173/#/ads)。可用 `Invoke-RestMethod http://127.0.0.1:5173/api/health -NoProxy` 核对网页代理与 API 连通，`comfyui` 应为 `connected`。
4. 启动报错时查看 `data/studio-logs/` 中对应服务的 stderr 日志。8188 为 ComfyUI，8001 为 FastAPI，5173 为 Vite。端口冲突时先核对占用进程及目录。路径迁移时用 `PROJECT2_PYTHON`、`PROJECT2_COMFY_HOME` 指向原有环境，必要时指定 `PROJECT2_PILLOW_PATH`。日常本地使用无需配置云端密钥。
5. 从私有快照恢复时，先解压到独立目录，保留快照内的 SQLite 与素材相对位置。从原机复用配套环境及前端依赖。GitHub 候选包用于源码展示，首次配置依赖参考 `requirements.txt`、`frontend/package-lock.json` 和下文各服务说明。

### 商业广告工作台

打开广告工作台，选择已保存项目或新建项目。在素材卡片中选主视觉和最多两张补充图，可拖动排序或放大查看。修改文案或模板后自动生成预览。「高级设置」可调整排版大字与画面说明，「保存项目」持久化编辑内容。选海报、详情图或 A4 格式后导出；视频设置与入口位于「基础视频工具」。

FFmpeg 使用现有 PATH 环境中的可执行文件。广告项目、导出及 AI 使用量保存在项目 SQLite，输出位于运行数据目录下的 `advertising/`。耳机交付及策划复验记录在 `data/advertising-case/`。

授权本轮千问策划时启用了 `PROJECT2_AD_PLAN_LIMIT=1`，沿用现有北京 DashScope 和 `qwen3-vl-plus` 配置。SQLite 按尝试扣减名额，当前已用完，重启不会重置。手动策划和所有本地导出均无需千问。用于复验的 `.code/verify_ads.py` 在存在已保存策划时直接复用返回结果。

首页摄影图来自本地 SDXL 样片，来源见 [前端说明](../frontend/README.md)。工作台、任务、素材与统计读取本地 API 的实时数据，生成结果保存在 `data/studio/`。

生成工作台现在默认选择「保真棚拍」，也可以切换「原版背景重绘」。保真棚拍使用独立的 SDXL 布景与 BiRefNet 抠图工作流，再合成主体、留白和接触阴影。原图里已有台面倒影或投影时，可在高级设置填写「主体底边」，以从原图顶部量到商品实际底部的百分比为准。留空使用自动抠图结果。

API 调用方可在 `POST /api/batches` 提交 `"workflow": "studio"` 选择保真棚拍，并可选填 `source_floor`。省略工作流字段仍使用旧版流程。保真棚拍的提示词主要描述背景、表面和现场光线。

### 多模态商品分析

上传后可用 `POST /api/vision/analyze` 提交已有的 `upload_id`，可选 `product_hint` 和 `style`。返回第 1 版结构化方案、参考类型和服务模型标识。原有生成接口继续接收用户确认或修改的提示词。

- 本地视觉服务启用后，设置 `PROJECT2_VISION_LOCAL_URL` 为兼容的 `/v1` 基地址、`PROJECT2_VISION_MODEL` 为服务中注册的模型，再启动项目 API。
- DashScope 经授权可设置 `PROJECT2_ENABLE_DASHSCOPE=1`，从已有环境读取基地址与密钥。每次云端请求必须明确提供 `allow_paid: true`，网页提供对应确认按钮。
- 商品分析按每次单独确认。图像编辑、成片评价与广告 AI 策划另有 SQLite 额度上限。
- 可运行 `& 'D:\Python312\python.exe' -B .code/verify_vision.py` 验收。云端实测还需显式传入 `--allow-paid`。

### AI 成片评价

以 `PROJECT2_REVIEW_LIMIT=4` 启动本轮验收，同时保留第二阶段的 DashScope 和 Qwen3-VL-Plus 配置。额度计数保存在 SQLite，重启不发放新额度。素材库勾选一组成片，在「AI 成片评价」同意云端处理后提交。勾选自动重生成时，系统会对不合格的本地 SDXL 成片应用评价给出的提示词调整，用保真棚拍生成新候选，再占用一次评价额度。同一链路最多两次。云端生成成片可评价，自动重生成限本地模式。

评价分七维，分数线为综合评分 ≥76，且商品一致性与主体完整性均 ≥65。高分报告若明确指出严重失真或不符合商业摄影要求，进入人工复核。推荐从达到分数线、无需复核且来源非 AI 推测的成片中按分数选择。页面显示生成及评价耗时和按 Token 估算费用，实际扣费以百炼账单为准。

### 千问高级生成

已获批准的北京 DashScope 实验由 `PROJECT2_ENABLE_IMAGE_EDIT=1` 和 `PROJECT2_IMAGE_EDIT_LIMIT=6` 控制。预算保留记录在 SQLite 中，重启服务不会重新发放额度。分析仍可分别通过 `PROJECT2_ENABLE_DASHSCOPE=1` 开启。执行 `.code/start-studio.ps1` 前在启动 API 的终端设置这些环境变量，并沿用已有 `DASHSCOPE_API_KEY` 和 `DASHSCOPE_BASE_URL`。更改上限前需要重新确认预算。

在工作台选择「千问图像编辑」，设定生成类型，并为主图及最多 3 张补充参考标注实际可见角度。在授权框内同意本批上传及预计价格后提交。任务没有对应参考时，PNG 内嵌「AI 推测图 · 未经实物核验」，预览、单张及 ZIP 下载使用同一成品。云端请求结果不明确时会进入待核对状态，平台不会自动重新提交收费请求。

## 单独运行后端

在项目根目录打开两个 PowerShell 终端。若现有 ComfyUI 已在本机 8188 提供服务，可直接使用该实例。也可用项目脚本启动独立的数据目录，加载原 ComfyUI 环境和原模型。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .code/start-comfy.ps1
```

在第二个终端启动一个 API 工作进程。

```powershell
& 'D:\Python312\python.exe' -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

访问 [Swagger](http://127.0.0.1:8001/docs)。健康检查为 `GET /api/health`。

1. 用 `POST /api/uploads` 将 JPG、JPEG、PNG 或 WebP 作为二进制请求体上传，最大 12 MiB，返回上传 ID。接口根据实际文件内容识别格式并解码校验。WebP、需要校正方向的图片等会自动转为 PNG。动图使用首帧。损坏文件会收到中文提示。
2. 用 `POST /api/batches` 提交 JSON，单图设一个风格且 `count_per_style` 为 1。批量可混合风格，每批最多 12 张。
3. 轮询 `GET /api/batches/{batch_id}`，查看逐图状态与批次终结比例。成功时用返回的 `image_url` 查看图片。明确失败时可向对应子任务的 `retry` 端点提交重试，种子与生成参数保持一致。

```json
{
  "upload_id": "替换为上传响应的 id",
  "product": "luxury perfume bottle",
  "category": "Fragrance",
  "styles": ["travertine", "noir"],
  "count_per_style": 1,
  "prompt": "premium fragrance campaign, clean product silhouette",
  "seed": 274139
}
```

任务状态依次涉及 `queued`、`submitting`、`submitted`、`running` 和终态 `succeeded`、`failed`。提交后暂时无法在 ComfyUI 队列或历史中找到的任务会进入 `uncertain`，系统继续核对该任务，避免重复提交。批次百分比表示已处理到结果或核对状态的张数。生成耗时取自 ComfyUI 的执行事件，缺失时返回空值。

项目任务和素材默认写入 `data/studio/`，独立 ComfyUI 的运行数据写入 `data/comfy/`。可用 `PROJECT2_DATA_DIR` 指定另一目录，用 `PROJECT2_COMFY_URL` 连接其他现有 ComfyUI 地址。

## 素材库、质量与统计

创建批次时可传自定义商品名称和 `category`。以前的 SQLite 数据会自动补充分类字段，原记录显示为未分类。归档图片在首次查询时补做质量检测。检查使用现有 NumPy 和 Pillow，若主 Python 环境没有 Pillow，默认从同版本 ComfyUI 自带 Python 的包目录加载。安装位置不同可设置 `PROJECT2_PILLOW_PATH` 指向包含 `PIL` 的目录。

| 接口 | 用法 |
| --- | --- |
| `GET /api/images` | 列出生成成功的素材。支持 `product` 名称包含查询、`category`、`style` 筛选和 `limit`、`offset` 分页。用空的 `category=` 查看未分类。 |
| `GET /api/history` | 查询各子任务当前状态，支持相同筛选及 `status`。历史重试明细通过批次的尝试记录接口查看。 |
| `GET /api/categories` | 已有商品分类，以及分类内批次和成功图数量。 |
| `GET /api/images/{id}` | 浏览器内预览原图。 |
| `GET /api/images/{id}/download` | 以 PNG 附件下载。 |
| `POST /api/images/zip` | 提交 `{"image_ids":["图片任务 UUID"]}`。每次最多 50 个 ID，归档原图合计最多 256 MiB，重复 ID 自动合并。 |
| `GET /api/images/{id}/quality` | 返回完整性、宽高、清晰度得分、判断和质量提示。 |
| `GET /api/batches/{id}/source` | 返回该批次上传的原图，用于与成片对比。 |
| `GET /api/statistics` | 返回可按商品、分类和风格筛选的成功率、失败计数、生成及排队耗时和费用汇总。 |

质量检测验证 PNG 结束标记、文件结构及完整解码。短边低于 768 像素会提示分辨率不足。清晰度用缩放至最长边最多 512 像素后的灰度拉普拉斯方差作为提示，低于 45 建议人工复核。低纹理图片也可能得到较低分数。分辨率和清晰度提示不阻止下载，完整性失败会在预览或下载时返回 HTTP 409。

成功率为成功子任务数除以成功加失败子任务数，以最新尝试状态为准，返回 0 到 1 间的小数。排队中和待核对任务不计入分母，无已判定任务时返回空值。总生成耗时和平均值基于最新尝试中有执行计时的任务，包含执行中失败的任务。费用按生成尝试统计，包含重试。本地运行标记为无 API 调用费，未估算电费或设备成本。未来付费记录可将提供方、币种、实际金额和凭据保存至 `attempt_billing`。仅有确认金额时才会按各自币种汇总，无确认金额时显示为待确认。

## 重跑真实验收

脚本会在空闲的本机 8188 和 8001 端口上启动测试服务，复用原模型，结束时关闭它启动的进程。每次运行的 SQLite、日志和成品写入独立的 `data/verification/` 子目录。批量验收会在执行中重启测试 API，并用隔离的损坏图片验证失败与修复后的重试。

```powershell
& 'D:\Python312\python.exe' -B .code/verify_real.py single
& 'D:\Python312\python.exe' -B .code/verify_real.py batch
& 'D:\Python312\python.exe' -B .code/verify_real.py library
```

`library` 验收会制作陶瓷杯和咖啡包装测试原图，经真实 ComfyUI 出图后校验历史、分类、筛选、下载、ZIP、质量报告和统计。在隔离的测试目录中还会临时替换一份成品以验证损坏、低分辨率和低清晰度提示，之后恢复原样。

网页服务运行时，可用 `& 'D:\Python312\python.exe' -B .code/verify_uploads.py` 回归上传格式及真实出图。

可将 `PROJECT2_VERIFY_API_PORT` 设为未使用端口，并给 `.code/verify_real.py` 加上 `--reuse-comfy`，在现有 8188 服务上共用 GPU，测试任务和 SQLite 仍独立归档。禁止联网的云端合约检查可运行 `& 'D:\Python312\python.exe' -B .code/verify_cloud_offline.py`。
