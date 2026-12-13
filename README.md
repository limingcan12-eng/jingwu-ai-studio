# 镜物 JINGWU STUDIO

**项目状态：已于 2026-12-13 通过用户最终验收并结项。** 求职展示可直接使用[简历条目、案例介绍与前后对比图](docs/portfolio/README.md)。

镜物是一套本地优先的商品视觉与商业广告工作台。上传商品原图，经过拍摄策划、批量生成、筛选和质量检查，最后把选中的成片做成商业海报、商品详情图或 A4 宣传单。

[作品集示例](docs/portfolio/README.md) · [本地启动与 API 说明](docs/local-run.md) · [发布前检查](docs/release.md)

## 核心功能

| 工作环节 | 能力 |
| --- | --- |
| 商品图生成 | 识别 JPG、JPEG、PNG、WebP 实际内容。使用保真棚拍或原版背景重绘，支持多风格批量、种子复现、队列进度及失败重试。 |
| 拍摄策划 | 可选千问视觉生成结构化商品分析和拍摄建议，提示词可编辑。可选千问图像编辑支持多参考图、不同角度、特写和场景。无资料支撑的角度及剖面带「AI 推测图」标记。 |
| 素材与评价 | 原图对比、分类和历史筛选、完整性与清晰度检查、PNG 和 ZIP 下载。可选七维 AI 评价、推荐、最多两次本地重生成及费用记录。 |
| 平面广告 | 从素材库选择主图与补充图，填写已核实商品事实，编辑文案。提供暗场破框、冷蓝轨道、斜切构成及标准排版，可预览与导出海报 PNG、详情 PNG、A4 300 DPI PDF。 |

原 FFmpeg 视频可在广告工作台的「基础视频工具」中使用。电影级视频、视频生成 API 及相关模型下载已取消。

## 技术与架构

- 前端为 React、TypeScript、Vite。
- 后端为 Python 3.12、FastAPI、Uvicorn、SQLite，使用 Pillow 和 NumPy 检查图片及渲染广告。
- 本地生成使用 ComfyUI、SDXL 和 BiRefNet。可选云端使用北京百炼的千问视觉和图像编辑。FFmpeg 用于已有的基础视频导出。

```mermaid
flowchart LR
    A["React 工作台 5173"] --> B["FastAPI 8001"]
    B --> D["SQLite 与本地素材"]
    B --> C["ComfyUI 8188"]
    C --> M["SDXL 与 BiRefNet"]
    B --> P["Pillow 平面广告导出"]
    B -. 用户授权且启用时 .-> Q["DashScope 千问"]
```

保真棚拍先运行 SDXL 生成空布景，再用 BiRefNet 提取主体和透明蒙版。后端将原始主体与布景、接触阴影合成，归档成片并检查完整性、尺寸和清晰度。素材库把成片交给版式模块，由版式模块生成巨型字体、边框与前景遮挡，输出可下载成品。

## 本地启动

准备现有 Windows Python 3.12、Node.js、ComfyUI Portable 和 SDXL、BiRefNet 权重。把 FFmpeg 加到 PATH 可使用基础视频。中文广告导出使用 Windows 系统字体。仓库仅包含应用代码、工作流和精选样片。

默认环境路径为 `D:\Python312\python.exe` 和 `D:\ComfyUI\ComfyUI_windows_portable`。路径不同可在启动前设置 `PROJECT2_PYTHON`、`PROJECT2_COMFY_HOME`。如果后端 Python 没有 Pillow，可设置 `PROJECT2_PILLOW_PATH` 指向现有兼容的 `site-packages`。

```powershell
Set-Location -LiteralPath 'D:\codex\项目2 图片与广告平台'
if (!(Test-Path frontend/dist/index.html)) { npm.cmd --prefix frontend run build }
pwsh.exe -NoProfile -ExecutionPolicy Bypass -File .code/start-studio.ps1
```

访问 [镜物工作台](http://127.0.0.1:5173/) 或 [API 文档](http://127.0.0.1:8001/docs)。进程监听本机。生成前请先确认 ComfyUI 的工作流节点和模型可用。已有 8000 测试接口独立保留。数据默认写入 `data/studio/`，独立 ComfyUI 输出和缓存写入 `data/comfy/`。

## 使用路径

1. 在「生成工作台」上传原图，填写商品、分类、布景和张数。保真棚拍可直接使用，也可将已配置的视觉策划结果填回提示词。
2. 到「批量任务」核对进度、尝试记录和失败原因，在「图片素材库」对比原图、筛选或批量下载。
3. 从成片进入「广告制作工作台」，确认商品事实，通过图片卡选择并排序主视觉与补充图，切换海报模板。右侧实时预览，完成后保存项目，按需导出海报、详情图和宣传单。

默认无需云端。云端开关、单次确认与试用额度说明见[本地运行文档](docs/local-run.md)。本地功能无 API 调用费。估算费用与供应商账单分开记录。

## 使用边界

本项目设计为本机单用户工具。公开部署前需要另外设计鉴权和数据权限。图片建议和评价分数需人工复核，商品规格以已确认资料为准。历史进度中的本机运行记录保存在 `data/` 下，公开候选只包含精选案例。
